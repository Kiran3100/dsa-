# =============================================================
# src/processors/common/ingestion/json_ingestion_stage.py
# -------------------------------------------------------------
# Bronze ingestion stage for JSON files.
#
# Supports:
#   - Newline-delimited JSON  (multiline: false)  ← GA4 exports,
#     Kafka sink files, BigQuery extracts
#   - Single-object / array  (multiline: true)   ← competitor
#     pricing snapshots, API response dumps
#
# All fields are kept as-is (string / inferred).
# Type casting is deferred to the Silver layer.
# =============================================================

import os
from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("json_ingestion")
class JsonIngestionStage(BaseStage):
    """
    Reads a JSON file (newline-delimited or single-object/array)
    into a Spark DataFrame.

    Config keys read from  source:  block in the job YAML
    --------------------------------------------------------
    path        : str   – file path relative to the connection base_path
    multiline   : bool  – False → newline-delimited  (default)
                          True  → single JSON array / wrapped object
    connection  : str   – connection name from connections.yaml
                          (used to resolve the full path)
    """

    def execute(self, df: DataFrame = None) -> DataFrame:
        source_config = self.context.config.get("source", {})

        file_path  = source_config.get("path")
        multiline  = source_config.get("multiline", False)
        conn_name  = source_config.get("connection")

        # ── Resolve full path via connection ──────────────────────
        if conn_name:
            conn = self.context.get_connection(conn_name)
            if hasattr(conn, "resolve_path"):
                file_path = conn.resolve_path(file_path)

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"JSON file not found: {file_path}")

        self.logger.info(
            f"📊 Reading JSON : {file_path} | multiline={multiline}"
        )

        spark = self.context.spark

        spark_df = (
            spark.read
                 .option("multiline",    str(multiline).lower())   # "true" / "false"
                 .option("inferSchema",  "false")                   # keep raw strings
                 .option("allowComments", "true")                   # tolerate // comments
                 .option("allowUnquotedFieldNames", "true")
                 .json(file_path)
        )

        row_count = spark_df.count()
        col_count = len(spark_df.columns)

        self.logger.info(f"📥 Loaded {row_count} rows, {col_count} cols")
        self.logger.info(f"📋 Schema: {spark_df.schema.simpleString()}")
        spark_df.show(5, truncate=False)

        return spark_df