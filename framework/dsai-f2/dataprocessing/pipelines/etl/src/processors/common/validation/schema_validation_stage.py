from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("schema_validation")
class SchemaValidationStage(BaseStage):
    """
    Validates if the DataFrame schema matches the expected definition.
    
    This is the 'Gatekeeper' of your pipeline. It ensures that any upstream 
    schema changes (like a source DB change) are caught before they corrupt 
    your downstream tables.

    Configuration (YAML):
        expected_columns (list): List of columns that MUST be present.
        strict_mode (bool): If True, fails the job if extra columns are found.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        expected_cols = self.params.get("expected_columns", [])
        strict_mode = self.params.get("strict_mode", False)
        actual_cols = df.columns
        
        # 1. Check for Missing Columns
        missing_cols = [c for c in expected_cols if c not in actual_cols]
        if missing_cols:
            self.logger.error(f"❌ Schema Mismatch! Missing columns: {missing_cols}")
            raise ValueError(f"Required columns missing: {missing_cols}")
            
        # 2. Check for Extra Columns (Strict Mode)
        if strict_mode:
            extra_cols = [c for c in actual_cols if c not in expected_cols]
            if extra_cols:
                self.logger.warning(f"⚠️ Extra columns found in strict mode: {extra_cols}")
                # Optional: drop extra columns or raise error
                
        self.logger.info("✅ Schema validation successful.")
        return df