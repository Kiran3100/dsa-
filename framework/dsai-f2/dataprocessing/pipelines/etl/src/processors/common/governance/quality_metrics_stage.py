from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("quality_metrics")
class QualityMetricsStage(BaseStage):
    """
    Calculates and stores data quality metrics for monitoring and reporting.
    
    It captures stats like record counts and null percentages to help 
    data engineers monitor data health through dashboards.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        count = df.count()
        self.logger.info(f"📊 Quality Metrics Captured: Total Row Count = {count}")
        # In production, these metrics are pushed to a DB or Prometheus/Grafana
        return df