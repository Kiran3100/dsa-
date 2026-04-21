from typing import Optional, List
from pyspark.sql import DataFrame, SparkSession
from common.core.interfaces.connection_factory import ConnectionFactory
from common.core.interfaces.job_context import JobContext
import logging

logger = logging.getLogger(__name__)

class DBBulkExtractor:
    """
    Extract bulk or incremental data from RDBMS using Spark JDBC.
    """

    def __init__(
        self,
        spark: SparkSession,
        connection_name: str,
        table: str,
        columns: Optional[List[str]] = None,
        incremental_column: Optional[str] = None
    ):
        self.spark = spark
        self.connection_name = connection_name
        self.table = table
        self.columns = columns
        self.incremental_column = incremental_column

        # Create JDBC connection via factory
        self.connection = ConnectionFactory.create(connection_name)

    def extract_full(self, context: JobContext) -> DataFrame:
        """
        Full table load (bulk).
        """
        logger.info(f"[{context.batch_id}] Starting FULL load for {self.table}")

        # Usage of get_connection() as per IBaseConnector contract
        jdbc_options = self.connection.get_connection()

        options = {
            **jdbc_options,
            "dbtable": self.table,
            "fetchsize": "10000"
        }

        df = self.spark.read.format("jdbc").options(**options).load()

        logger.info(f"[{context.batch_id}] Full load completed")
        return self._select_columns(df)

    def extract_incremental(
        self,
        context: JobContext,
        last_watermark
    ) -> DataFrame:
        """
        Incremental load using watermark column.
        """
        if not self.incremental_column:
            raise ValueError("incremental_column must be provided for incremental load")

        logger.info(
            f"[{context.batch_id}] Starting INCREMENTAL load for {self.table} "
            f"from {self.incremental_column} > {last_watermark}"
        )

        # Usage of get_connection() as per IBaseConnector contract
        jdbc_options = self.connection.get_connection()

        query = f"""
        (SELECT *
         FROM {self.table}
         WHERE {self.incremental_column} > '{last_watermark}') AS t
        """

        options = {
            **jdbc_options,
            "dbtable": query,
            "fetchsize": "10000"
        }

        df = self.spark.read.format("jdbc").options(**options).load()

        logger.info(f"[{context.batch_id}] Incremental load completed")
        return self._select_columns(df)

    def _select_columns(self, df: DataFrame) -> DataFrame:
        if self.columns:
            return df.select(*self.columns)
        return df
