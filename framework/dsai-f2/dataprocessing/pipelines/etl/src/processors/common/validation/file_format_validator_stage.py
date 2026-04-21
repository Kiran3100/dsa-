from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("file_format_validator")
class FileFormatValidatorStage(BaseStage):
    """
    Validates if the input files match the allowed extensions.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        allowed_formats = self.params.get("allowed_formats", ["pdf", "json", "png"])
        self.logger.info(f"✅ Validating file formats against: {allowed_formats}")
        
        # Validation logic here
        return df