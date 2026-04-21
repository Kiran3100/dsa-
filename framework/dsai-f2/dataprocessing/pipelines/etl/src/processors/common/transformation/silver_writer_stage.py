""" Final write to Delta Lake (Silver Layer) """

from pyspark.sql import DataFrame
from pyspark.sql.functions import col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("silver_writer_stage")
class SilverWriterStage(BaseStage):
    
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None

        target_config = self.context.config.get("target", {})
        
        # ── Resolve path against connection base_path ──────────────
        relative_path = target_config.get("path") or self.params.get("path")

        if not relative_path:
            self.logger.error("❌ 'path' is mandatory for SilverWriterStage.")
            return df

        conn_name = target_config.get("connection") or self.params.get("connection")
        print(f"[debub] conn name {conn_name}")

        if conn_name:
            conn = self.context.get_connection(conn_name)
            print(f"[DEBUG] conn type: {type(conn)}")
            print(f"[DEBUG] has base_path: {hasattr(conn, 'base_path')}")
            print(f"[DEBUG] has resolve_path: {hasattr(conn, 'resolve_path')}")
            
            if hasattr(conn, "resolve_path"):
                full_path = conn.resolve_path(relative_path)
                self.logger.info(f"🔗 Resolved path via '{conn_name}': {full_path}")
            elif hasattr(conn, "base_path") and conn.base_path:
                base = conn.base_path.rstrip("/")
                rel  = relative_path.lstrip("/")
                full_path = f"{base}/{rel}"
            else:
                full_path = relative_path
                self.logger.warning(f"⚠️ No base_path on connection '{conn_name}'")
        else:
            full_path = relative_path

        # ── Write options ───────────────────────────────────────────
        write_options = target_config.get("write_options", {})
        mode          = write_options.get("mode") or self.params.get("mode", "overwrite")
        format_type   = target_config.get("format", "delta")
        partition_by  = write_options.get("partition_by", [])
        
        self.logger.info(f"Writing DataFrame to Silver Layer → {full_path}")

        writer = df.write.mode(mode).format(format_type)
        if partition_by:
            writer = writer.partitionBy(*partition_by)

        writer.save(full_path)

        return df