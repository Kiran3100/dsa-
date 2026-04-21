# src/processors/common/silver/reader/bronze_reader_stage.py
from pyspark.sql import DataFrame

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("bronze_reader")
class BronzeReaderStage(BaseStage):
    """
    Reads a Delta table from the Bronze layer into a Spark DataFrame.

    Config (source block in job YAML):
    -----------------------------------
    source:
      delta_path: s3a://bronze/orders      # full path
      # OR
      connection: raw_data_s3              # connection name
      path: orders                         # relative path → resolved via connection
    """

    def execute(self, df: DataFrame = None) -> DataFrame:

        self.logger.info("========== BRONZE READER STAGE STARTED ==========")

        source_config = self.context.config.get("source", {})

        # ── Resolve path ──────────────────────────────────────────
        delta_path = source_config.get("delta_path")
        conn_name  = source_config.get("connection")
        rel_path   = source_config.get("path")

        if not delta_path:
            if conn_name and rel_path:
                conn = self.context.get_connection(conn_name)
                if hasattr(conn, "resolve_path"):
                    delta_path = conn.resolve_path(rel_path)
                elif hasattr(conn, "base_path") and conn.base_path:
                    delta_path = f"{conn.base_path.rstrip('/')}/{rel_path.lstrip('/')}"
                else:
                    delta_path = rel_path
            else:
                raise ValueError(
                    "BronzeReaderStage requires either 'source.delta_path' "
                    "or 'source.connection' + 'source.path' in job YAML"
                )

        self.logger.info(f"Reading Bronze Delta table from: {delta_path}")

        spark = self.context.spark

        try:
            result_df = spark.read.format("delta").load(delta_path)
        except Exception as e:
            raise RuntimeError(
                f"BronzeReaderStage failed to read Delta table at '{delta_path}': {e}"
            )

        row_count = result_df.count()
        col_count  = len(result_df.columns)

        self.logger.info(f"Loaded {row_count:,} rows | {col_count} columns")
        self.logger.info(f"Schema: {result_df.schema.simpleString()}")
        result_df.show(3, truncate=False)

        self.logger.info("========== BRONZE READER STAGE COMPLETED ==========")

        return result_df