from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("bronze_reader")
class BronzeReaderStage(BaseStage):

    def execute(self, df: DataFrame = None) -> DataFrame:

        source_config = self.context.config.get("source", {})

        path = source_config.get("path")
        format_type = source_config.get("format", "parquet")

        if not path:
            raise ValueError("Source path not defined")
            
        conn_name = source_config.get("connection")
        if conn_name:
            conn = self.context.get_connection(conn_name)
            
            if hasattr(conn, "resolve_path"):
                path = conn.resolve_path(path)
                self.logger.info(f"🔗 Resolved reader path via '{conn_name}': {path}")
            elif hasattr(conn, "base_path") and conn.base_path:
                base = conn.base_path.rstrip("/")
                rel = path.lstrip("/")
                path = f"{base}/{rel}"
            else:
                self.logger.warning(f"⚠️ No base_path on connection '{conn_name}'")

        self.logger.info(f"📂 Reading Bronze data from {path} [format={format_type}]")

        df = self.spark.read.format(format_type).load(path)

        self.logger.info(f"📊 Bronze rows read: {df.count()}")

        return df