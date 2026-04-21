from pyspark.sql import functions as F
from src.utils.logger import Logger

class FeatureUtils:
    """
    Helper methods for common feature engineering tasks 
    like windowing and date math.
    """

    @staticmethod
    def get_window_spec(partition_by, order_by, window_range=None):
        """
        Creates a Spark Window Specification dynamically.
        Used by the window_aggregator.py processor.
        """
        from pyspark.sql.window import Window
        
        Logger.info(f"Creating window spec partitioned by {partition_by}")
        spec = Window.partitionBy(partition_by).orderBy(order_by)
        
        if window_range:
            # Range is expected in seconds (e.g., 7 days = 7 * 24 * 60 * 60)
            spec = spec.rangeBetween(-window_range, 0)
            
        return spec

    @staticmethod
    def calculate_age_in_days(col_name):
        """Calculates days between a date column and today."""
        return F.datediff(F.current_date(), F.col(col_name))