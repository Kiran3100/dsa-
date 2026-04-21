# src/processors/common/silver/writer/silver_writer_stage.py
from pyspark.sql import DataFrame

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("silver_writer")
class SilverWriterStage(BaseStage):
    """
    Writes the cleaned/transformed DataFrame to the Silver Delta layer.

    Identical pattern to bronze_writer_stage.py — reads target config,
    resolves path via silver_data_s3 connection, writes Delta format.

    Config (target block in job YAML):
    -----------------------------------
    target:
      connection: silver_data_s3
      path: sku_clean              # → s3a://silver/sku_clean
      format: delta
      write_options:
        mode: overwrite            # silver uses overwrite (full refresh)
        merge_schema: true
        partition_by:
          - ingestion_date
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== SILVER WRITER STAGE STARTED ==========")

        if df is None:
            self.logger.error("No data to write to Silver.")
            return None

        target_config = self.context.config.get("target", {})

        # ── Resolve path via connection ────────────────────────────
        relative_path = target_config.get("path") or self.params.get("path")

        if not relative_path:
            raise ValueError(
                "SilverWriterStage requires 'path' in target config"
            )

        conn_name = (
            target_config.get("connection")
            or self.params.get("connection")
        )

        if conn_name:
            conn = self.context.get_connection(conn_name)

            if hasattr(conn, "resolve_path"):
                full_path = conn.resolve_path(relative_path)
                self.logger.info(
                    f"Resolved path via connection '{conn_name}': "
                    f"{relative_path} → {full_path}"
                )
            elif hasattr(conn, "base_path") and conn.base_path:
                base      = conn.base_path.rstrip("/")
                rel       = relative_path.lstrip("/")
                full_path = f"{base}/{rel}"
                self.logger.info(f"Joined base_path + path: {full_path}")
            else:
                full_path = relative_path
                self.logger.warning(
                    f"No base_path on connection '{conn_name}' — "
                    f"using raw path: {full_path}"
                )
        else:
            full_path = relative_path
            self.logger.warning(
                f"No connection configured — using raw path: {full_path}"
            )

        # ── Write options ──────────────────────────────────────────
        write_options = target_config.get("write_options", {})
        save_mode     = write_options.get("mode")    or self.params.get("save_mode", "overwrite")
        format_type   = target_config.get("format",   "delta")
        partition_by  = write_options.get("partition_by", [])
        merge_schema  = write_options.get("merge_schema", True)

        row_count = df.count()

        self.logger.info(
            f"Silver Writer: writing {row_count:,} rows to {full_path} "
            f"[format={format_type} | mode={save_mode}]"
        )
        self.logger.info(f"Schema: {df.schema.simpleString()}")

        # ── Build and execute writer ───────────────────────────────
        writer = df.write.mode(save_mode).format(format_type)

        if merge_schema:
            writer = writer.option("mergeSchema", "true")

        if partition_by:
            writer = writer.partitionBy(*partition_by)
            self.logger.info(f"Partitioned by: {partition_by}")

        writer.save(full_path)

        self.logger.info(f"Silver write complete → {full_path}")
        self.logger.info("========== SILVER WRITER STAGE COMPLETED ==========")

        return df