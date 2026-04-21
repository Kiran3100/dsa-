# src/processors/common/silver/merge/multi_table_writer_stage.py
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from src.processors.base.base_stage import BaseStage
from src.pipeline.stage_registry import StageRegistry


@StageRegistry.register("multi_table_writer")
class MultiTableWriterStage(BaseStage):
    """
    Reads multiple named DataFrames from context (stored by feature_builder)
    and writes each to its configured Silver Delta path.

    Appends audit columns (ingestion_timestamp, ingestion_date, source_system)
    to each output table before writing.

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      multi_table_writer:
        outputs:
          demand_signals:
            connection: silver_data_s3
            path: features/demand_signals
            mode: overwrite
            partition_by: [ingestion_date]
          inventory_features:
            connection: silver_data_s3
            path: features/inventory_features
            mode: overwrite
            partition_by: [ingestion_date]
          competitor_pricing:
            connection: silver_data_s3
            path: features/competitor_pricing
            mode: overwrite
            partition_by: [ingestion_date]

    Scenarios handled:
    - Table not found in context → warning + skip (don't fail full job)
    - Connection resolution failure → falls back to raw path + warning
    - Empty DataFrame → still writes (valid Delta table with 0 rows)
    - Write failure → raises (fail fast — don't silently skip)
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== MULTI TABLE WRITER STAGE STARTED ==========")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("multi_table_writer", self.params)
        )

        outputs: dict = params.get("outputs", {})

        if not outputs:
            raise ValueError(
                "MultiTableWriterStage: no outputs configured. "
                "Add stage_params.multi_table_writer.outputs in job YAML."
            )

        self.logger.info(f"Tables to write: {list(outputs.keys())}")

        written    = []
        skipped    = []
        total_rows = 0

        for table_name, output_cfg in outputs.items():

            self.logger.info(f"--- Writing: '{table_name}' ---")

            # ── Retrieve DataFrame from context ────────────────────
            out_df = self.context.get_temp_df(table_name)

            if out_df is None:
                self.logger.warning(
                    f"  '{table_name}' not found in context — skipping. "
                    f"Check that feature_builder ran successfully for this group."
                )
                skipped.append(table_name)
                continue

            # ── Add audit columns ──────────────────────────────────
            out_df = (
                out_df
                .withColumn("ingestion_timestamp", F.current_timestamp())
                .withColumn("ingestion_date",      F.current_date())
                .withColumn("source_system",       F.lit(f"silver_merge_{table_name}"))
            )

            # ── Resolve full write path ────────────────────────────
            conn_name = output_cfg.get("connection", "silver_data_s3")
            rel_path  = output_cfg.get("path", f"features/{table_name}")
            full_path = self._resolve_path(conn_name, rel_path)

            # ── Write options ──────────────────────────────────────
            mode         = output_cfg.get("mode", "overwrite")
            partition_by = output_cfg.get("partition_by", ["ingestion_date"])
            merge_schema = output_cfg.get("merge_schema", True)

            row_count = out_df.count()

            self.logger.info(f"  Path         : {full_path}")
            self.logger.info(f"  Mode         : {mode}")
            self.logger.info(f"  Rows         : {row_count:,}")
            self.logger.info(f"  Columns      : {out_df.columns}")
            self.logger.info(f"  Partition by : {partition_by}")

            if row_count == 0:
                self.logger.warning(
                    f"  '{table_name}' has 0 rows. "
                    f"Writing empty Delta table (valid — preserves schema)."
                )

            # ── Write ──────────────────────────────────────────────
            try:
                writer = (
                    out_df.write
                          .mode(mode)
                          .format("delta")
                          .option("mergeSchema", str(merge_schema).lower())
                )

                if partition_by:
                    writer = writer.partitionBy(*partition_by)

                writer.save(full_path)

                self.logger.info(f"  Written successfully → {full_path} ({row_count:,} rows)")
                written.append(table_name)
                total_rows += row_count

            except Exception as e:
                raise RuntimeError(
                    f"MultiTableWriterStage: failed to write '{table_name}' "
                    f"to '{full_path}': {e}"
                ) from e

        # ── Final summary ──────────────────────────────────────────
        self.logger.info(
            f"Write summary → written: {written} | "
            f"skipped: {skipped} | total rows written: {total_rows:,}"
        )

        if skipped:
            self.logger.warning(
                f"Skipped tables: {skipped}. "
                f"These feature groups were not built by feature_builder."
            )

        self.logger.info("========== MULTI TABLE WRITER STAGE COMPLETED ==========")

        return df

    def _resolve_path(self, conn_name: str, rel_path: str) -> str:
        """Resolve a relative path via a named connection."""
        if "://" in rel_path:
            return rel_path

        try:
            conn = self.context.get_connection(conn_name)
            if hasattr(conn, "resolve_path"):
                return conn.resolve_path(rel_path)
            elif hasattr(conn, "base_path") and conn.base_path:
                return f"{conn.base_path.rstrip('/')}/{rel_path.lstrip('/')}"
        except Exception as e:
            self.logger.warning(
                f"  Could not resolve path via connection '{conn_name}': {e}. "
                f"Using raw path: {rel_path}"
            )

        return rel_path