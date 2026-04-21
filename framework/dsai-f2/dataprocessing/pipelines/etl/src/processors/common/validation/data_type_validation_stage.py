from pyspark.sql import DataFrame
from pyspark.sql.functions import col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("data_type_validation")
class DataTypeValidationStage(BaseStage):
    """
    Validates data integrity by checking if values in a column can be safely 
    cast to the target type without becoming NULL.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        checks = self.params.get("checks", {}) # e.g., {"age": "int", "dob": "date"}
        
        for c, t in checks.items():
            if c in df.columns:
                # If we cast and it becomes NULL where it wasn't NULL before, it's a type mismatch
                mismatch_count = df.filter(col(c).isNotNull() & col(c).cast(t).isNull()).count()
                if mismatch_count > 0:
                    self.logger.error(f"❌ {mismatch_count} rows in '{c}' failed {t} type validation!")
                    raise ValueError(f"Data type mismatch in column {c}")
                    
        return df