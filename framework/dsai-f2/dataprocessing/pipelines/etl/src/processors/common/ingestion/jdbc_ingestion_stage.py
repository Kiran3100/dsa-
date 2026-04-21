from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("jdbc_ingestion")
class JdbcIngestionStage(BaseStage):

    def execute(self, df: DataFrame = None) -> DataFrame:

        source_config = self.context.config.get("source", {})
        
        connection_name = source_config.get("connection") or self.params.get("connection")
        table = source_config.get("table") or self.params.get("table")

        conn = self.context.get_connection(connection_name)

        jdbc_options = conn.get_connection()
        reader_options = source_config.get("reader_options", {})
        for k, v in reader_options.items():
            # Convert snake_case to camelCase for standard JDBC partition options
            if k == "partition_column": k = "partitionColumn"
            elif k == "lower_bound": k = "lowerBound"
            elif k == "upper_bound": k = "upperBound"
            elif k == "num_partitions": k = "numPartitions"
            jdbc_options[k] = str(v)

        jdbc_options["dbtable"] = table

        self.logger.info(f"Reading table {table} with options: {jdbc_options}")

        df = self.context.spark.read \
            .format("jdbc") \
            .options(**jdbc_options) \
            .load()

        # Log schema
        self.logger.info(f"📊 Extracted Schema: {df.schema.simpleString()}")

        # Log row count
        row_count = df.count()
        self.logger.info(f"📥 Total rows extracted from database: {row_count}")

        # log sample rows
        self.logger.info("📋 Sample rows from database:")
        df.show(5, truncate=False) 

        return df