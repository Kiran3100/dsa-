"""
Standardizes data types by casting columns to specified Spark types.
"""
from pyspark.sql import DataFrame
from pyspark.sql.functions import col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("type_cast_stage")
class TypeCastStage(BaseStage):
    """
    Standardizes data types by casting columns to specified Spark types 
    (e.g., String to Integer, Long to Timestamp) based on a provided schema mapping.
    """
    
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None
            
        # mapping example: {"order_id": "int", "amount": "double", "txn_date": "timestamp"}
        casting_map = self.params.get("casting_map", {})
        
        if not casting_map:
            self.logger.warning("No casting map provided for TypeCastStage.")
            return df

        self.logger.info(f"🔢 Casting columns to new types: {list(casting_map.keys())}")
        
        for column, d_type in casting_map.items():
            if column in df.columns:
                df = df.withColumn(column, col(column).cast(d_type))
            else:
                self.logger.warning(f"Column '{column}' not found in DataFrame, skipping cast.")
                
        return df