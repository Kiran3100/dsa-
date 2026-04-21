from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("column_level_security")
class ColumnLevelSecurityStage(BaseStage):
    """
    Enforces security by dropping columns that are not permitted for the current target.
    Basically a whitelist filter for columns.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        allowed_columns = self.params.get("allowed_columns", [])
        
        if not allowed_columns:
            self.logger.warning("No allowed_columns list provided. Passing original DataFrame.")
            return df

        # Identify columns that are not in the allowed list
        cols_to_drop = [c for c in df.columns if c not in allowed_columns]
        
        if cols_to_drop:
            self.logger.info(f"🚫 Dropping unauthorized columns: {cols_to_drop}")
            return df.drop(*cols_to_drop)
            
        return df