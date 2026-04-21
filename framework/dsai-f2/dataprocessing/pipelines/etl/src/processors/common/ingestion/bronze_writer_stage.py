# src/processors/common/writer/bronze_writer_stage.py
"""
Persists raw data into the Bronze (Landing) layer.
"""
from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("bronze_writer")
class BronzeWriterStage(BaseStage):
    """
    Writes the current DataFrame to the Bronze zone as-is.
    Params:
        path (str): Target path relative to connection base_path.
        save_mode (str): 'append' or 'overwrite'. Default: 'append'.
    """

    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            self.logger.error("❌ No data to write to Bronze.")
            return None

        target_config = self.context.config.get("target", {})

        def normalize_path(path: str) -> str:
            # remove leading/trailing slashes
            path = path.strip("/")

            # ❌ remove accidental layer prefix
            if path.startswith("bronze/"):
                path = path.replace("bronze/", "", 1)

            return path

        # ── Resolve path against connection base_path ──────────────
        relative_path = target_config.get("path") or self.params.get("path")

        if not relative_path:
            raise ValueError("BronzeWriterStage requires 'path' in target config")

        conn_name = target_config.get("connection") or self.params.get("connection")

        if conn_name:
            conn = self.context.get_connection(conn_name)

            # ✅ Use resolve_path() — base_path is an attribute not in connect() dict
            if hasattr(conn, "resolve_path"):
                full_path = conn.resolve_path(normalize_path(relative_path))
                self.logger.info(
                    f"🔗 Resolved path via connection '{conn_name}': "
                    f"{relative_path} → {full_path}"
                )
            elif hasattr(conn, "base_path") and conn.base_path:
                # Fallback — manual join if resolve_path not available
                base = conn.base_path.rstrip("/")
                rel  = normalize_path(relative_path)
                full_path = f"{base}/{rel}"
                self.logger.info(
                    f"🔗 Joined base_path + path: {full_path}"
                )
            else:
                # Local connection or no base_path — use path as-is
                full_path = normalize_path(relative_path)
                self.logger.warning(
                    f"⚠️  No base_path on connection '{conn_name}' — "
                    f"using raw path: {full_path}"
                )
        else:
            full_path = normalize_path(relative_path)
            self.logger.warning(f"⚠️  No connection configured — using raw path: {full_path}")

        # ── Write options ───────────────────────────────────────────
        write_options = target_config.get("write_options", {})
        save_mode     = write_options.get("mode") or self.params.get("save_mode", "append")
        format_type   = target_config.get("format", "delta")
        partition_by  = write_options.get("partition_by", [])
        merge_schema  = write_options.get("merge_schema", True)

        self.logger.info(
            f"💾 Bronze Writer: Saving to {full_path} "
            f"[format={format_type}, mode={save_mode}]"
        )

        # ── Execute write ───────────────────────────────────────────
        writer = df.write.mode(save_mode).format(format_type)

        if merge_schema:
            writer = writer.option("mergeSchema", "true")

        if partition_by:
            writer = writer.partitionBy(*partition_by)

        writer.save(full_path)

        self.logger.info(f"✅ Bronze write complete → {full_path}")
        return df