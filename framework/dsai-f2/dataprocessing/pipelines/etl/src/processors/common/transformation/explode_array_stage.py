"""
Transforms array columns into multiple rows using Spark explode.
"""
from pyspark.sql import DataFrame
from pyspark.sql.functions import explode, col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("explode_array")
class ExplodeArrayStage(BaseStage):
    """
    Normalizes data by exploding an array column into multiple rows.
    Params:
        input_col: The array column to explode.
        alias: (Optional) New name for the exploded column. 
               If not provided, it will overwrite or use the input_col name.
    """
    
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        input_col = self.params.get("input_col")
        alias = self.params.get("alias", input_col)
        
        if not input_col:
            self.logger.error("❌ 'input_col' is mandatory for ExplodeArrayStage.")
            raise ValueError("ExplodeArrayStage requires 'input_col' parameter.")

        if input_col in df.columns:
            self.logger.info(f"💥 Exploding array column '{input_col}' into rows (alias: '{alias}').")
            
            # Use explode function to create new rows
            df = df.withColumn(alias, explode(col(input_col)))
            
            # If we used an alias different from input_col, we might want to drop the original array
            if alias != input_col:
                df = df.drop(input_col)
                
            return df
        
        self.logger.warning(f"⚠️ Column '{input_col}' not found. Skipping explode.")
        return df