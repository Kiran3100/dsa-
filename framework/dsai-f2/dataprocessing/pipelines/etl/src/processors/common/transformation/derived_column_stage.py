from pyspark.sql import DataFrame
from pyspark.sql.functions import expr
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("derived_column")
class DerivedColumnStage(BaseStage):
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        # Example: {"full_name": "concat(first_name, ' ', last_name)", "total_price": "qty * unit_price"}
        derivations = self.params.get("derivations", {})
        
        self.logger.info(f"✨ Creating {len(derivations)} derived columns.")
        
        for new_col, expression in derivations.items():
            # expr() allows us to use SQL-like strings directly from YAML
            df = df.withColumn(new_col, expr(expression))
            
        return df