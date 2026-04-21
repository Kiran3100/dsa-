from pyspark.sql import DataFrame
from pyspark.sql.functions import col, trim
from pyspark.sql.types import StringType
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("trim_columns")
class TrimColumnsStage(BaseStage):
    """
    Cleans string columns by stripping leading and trailing whitespace characters.

    Hidden spaces often cause join failures and incorrect filtering results. 
    This stage can automatically detect all string-type columns if no specific 
    list is provided.

    Configuration (YAML):
        columns (list, optional): Specific columns to trim. If not provided, 
        all string columns in the schema are processed.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        target_cols = self.params.get("columns")
        if not target_cols:
            target_cols = [f.name for f in df.schema.fields if isinstance(f.dataType, StringType)]
            
        self.logger.info(f"✂️ Trimming whitespaces from: {target_cols}")
        for c in target_cols:
            if c in df.columns:
                df = df.withColumn(c, trim(col(c)))
        return df