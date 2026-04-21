# src/processors/common/ingestion/csv_ingestion_stage.py
import os
from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("csv_ingestion")
class CsvIngestionStage(BaseStage):
    """
    Reads CSV file → Spark DataFrame natively via Spark.
    No pandas needed — Spark reads CSV directly.
    """
    def execute(self, df: DataFrame = None) -> DataFrame:
        source_config = self.context.config.get("source", {})

        file_path    = source_config.get("path")
        delimiter    = source_config.get("delimiter", ",")
        has_header   = source_config.get("header", True)
        encoding     = source_config.get("encoding", "utf-8")
        conn_name    = source_config.get("connection")

        # ── Resolve path via connection ────────────────────────────
        if conn_name:
            conn = self.context.get_connection(conn_name)
            if hasattr(conn, "resolve_path"):
                file_path = conn.resolve_path(file_path)

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"CSV file not found: {file_path}")

        self.logger.info(
            f"📊 Reading CSV: {file_path} | "
            f"delimiter='{delimiter}' | header={has_header}"
        )

        spark    = self.context.spark
        spark_df = spark.read \
            .option("header",    str(has_header).lower()) \
            .option("delimiter", delimiter) \
            .option("encoding",  encoding) \
            .option("inferSchema", "false") \
            .csv(file_path)

        self.logger.info(f"📊 Extracted Schema: {spark_df.schema.simpleString()}")
        self.logger.info(f"📥 Total rows extracted from CSV: {spark_df.count()}")
        self.logger.info("📋 Sample rows from CSV:")
        spark_df.show(5, truncate=False)

        return spark_df