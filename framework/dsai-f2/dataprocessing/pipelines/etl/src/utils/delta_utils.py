"""
Utilities for interacting with Delta Lake.
"""
from typing import Any, List
from delta.tables import DeltaTable
from pyspark.sql import SparkSession, DataFrame

from .logger import get_logger
from .exceptions import FrameworkException

logger = get_logger(__name__)

class DeltaUtils:
    """
    Helper methods for Delta tables.
    """
    
    @staticmethod
    def is_delta_table(spark: SparkSession, path: str) -> bool:
        """Check if a path is a Delta table."""
        return DeltaTable.isDeltaTable(spark, path)

    @staticmethod
    def optimize(spark: SparkSession, table_path: str) -> None:
        """
        Run optimize on a Delta table.
        """
        try:
            if DeltaUtils.is_delta_table(spark, table_path):
                logger.info(f"Optimizing Delta table at {table_path}")
                delta_table = DeltaTable.forPath(spark, table_path)
                delta_table.optimize().executeCompaction()
            else:
                logger.warning(f"Path {table_path} is not a Delta table, skipping optimize.")
        except Exception as e:
            logger.error(f"Failed to optimize table {table_path}", extra={"error": str(e)})
            
    @staticmethod
    def merge(spark: SparkSession, target_path: str, source_df: DataFrame, primary_keys: List[str], schema_evolution: bool = True) -> None:
        """
        Merge source dataframe into target Delta table.
        """
        try:
            if not DeltaUtils.is_delta_table(spark, target_path):
                # If not exists, strict write should handle it, but merge requires existing table often.
                # Here we assume it might be a new table scenario handled by caller, or we init it.
                logger.info(f"Target table {target_path} does not exist. Creating new table.")
                source_df.write.format("delta").mode("overwrite").save(target_path)
                return

            delta_table = DeltaTable.forPath(spark, target_path)
            
            # Construct merge condition
            condition = " AND ".join([f"target.{pk} = source.{pk}" for pk in primary_keys])
            
            merge_builder = delta_table.alias("target").merge(
                source_df.alias("source"),
                condition
            )
            
            if schema_evolution:
                # Enable schema evolution for merge if needed via Spark conf, 
                # but standard merge syntax usually implies updating definitions.
                pass 

            merge_builder.whenMatchedUpdateAll().whenNotMatchedInsertAll().execute()
            logger.info(f"Successfully merged data into {target_path}")
            
        except Exception as e:
            raise FrameworkException(f"Merge failed for {target_path}: {str(e)}")
