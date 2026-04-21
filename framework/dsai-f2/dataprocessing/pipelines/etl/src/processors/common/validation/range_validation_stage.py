from pyspark.sql import DataFrame
from pyspark.sql.functions import col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("range_validation")
class RangeValidationStage(BaseStage):
    """
    Checks if column values are within a specified Minimum and Maximum range.
    
    Configuration (YAML):
        validation_rules:
          - column: "age"
            min: 0
            max: 120
          - column: "order_amount"
            min: 1
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        rules = self.params.get("validation_rules", [])
        
        for rule in rules:
            c = rule.get("column")
            v_min = rule.get("min")
            v_max = rule.get("max")
            
            if c in df.columns:
                # Filter records that violate the range
                if v_min is not None:
                    invalid_count = df.filter(col(c) < v_min).count()
                    if invalid_count > 0:
                        self.logger.warning(f"⚠️ {invalid_count} rows in '{c}' are below minimum {v_min}")
                
                if v_max is not None:
                    invalid_count = df.filter(col(c) > v_max).count()
                    if invalid_count > 0:
                        self.logger.warning(f"⚠️ {invalid_count} rows in '{c}' are above maximum {v_max}")
                        
        return df