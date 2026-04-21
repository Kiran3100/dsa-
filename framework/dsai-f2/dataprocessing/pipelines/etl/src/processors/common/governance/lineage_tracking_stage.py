from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("lineage_tracking")
class LineageTrackingStage(BaseStage):
    """
    Captures and logs data lineage metadata (Source to Target mapping).
    
    This stage records metadata about the data flow which can be integrated 
    with lineage tools (like DataHub or OpenLineage) to visualize data flow.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        # Business Logic: Log lineage info to a central audit table or log file
        source = self.params.get("source_name")
        target = self.params.get("target_name")
        self.logger.info(f"📍 Lineage Tracked: Source [{source}] -> Target [{target}]")
        return df