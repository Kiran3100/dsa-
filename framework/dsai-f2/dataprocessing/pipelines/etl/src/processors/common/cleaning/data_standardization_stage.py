from pyspark.sql import DataFrame
from pyspark.sql.functions import col, upper, lower
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("data_standardization")
class DataStandardizationStage(BaseStage):
    """
    Ensures text data uniformity by converting string cases.

    Consistency in casing is vital for categorical grouping and standardized 
    reporting (e.g., ensuring 'New York' and 'new york' are treated as the same entity).

    Configuration (YAML):
        case (str): Target case, either "upper" or "lower". Defaults to "upper".
        columns (list): List of string columns to transform.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        case = self.params.get("case", "upper")
        columns = self.params.get("columns", [])
        
        self.logger.info(f"🔡 Converting columns {columns} to {case} case.")
        for c in columns:
            if c in df.columns:
                df = df.withColumn(c, upper(col(c)) if case == "upper" else lower(col(c)))
        return df