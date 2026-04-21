"""
Context object that carries shared resources across all pipeline stages.
"""
from pyspark.sql import SparkSession
import logging

class StageContext:
    """
    Holds environment-specific resources.
    
    Attributes:
        spark (SparkSession): The active Spark session.
        config (dict): Global configuration dictionary.
        logger (logging.Logger): Centralized logger instance.
        dimensions (dict): Cached dimension DataFrames for enrichment.
    """
    
    def __init__(self, spark: SparkSession, config: dict, runtime_context=None):
        self.spark = spark
        self.config = config
        self.runtime_context = runtime_context
        self.logger = logging.getLogger("DataPipeline")
        self.dimensions = {}
        self.temp_dfs = {}

    def get_connection(self, name: str):
        """Retrieves an initialized connection."""
        if self.runtime_context:
            return self.runtime_context.get_connection(name)
        raise ValueError("Runtime context not available to fetch connection")

    def set_dimension(self, name: str, df):
        """Caches a dimension DataFrame for later use in joins."""
        self.dimensions[name] = df

    def get_dimension(self, name: str):
        """Retrieves a cached dimension DataFrame."""
        return self.dimensions.get(name)

    def set_temp_df(self, name: str, df):
        """Caches a temporary DataFrame for later use in downstream stages."""
        self.temp_dfs[name] = df

    def get_temp_df(self, name: str):
        """Retrieves a cached temporary DataFrame."""
        return self.temp_dfs.get(name)