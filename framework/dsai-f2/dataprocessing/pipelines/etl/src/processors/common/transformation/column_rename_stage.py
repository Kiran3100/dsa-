"""
Renames DataFrame columns from source-specific names to standardized internal naming.
"""
from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("column_rename")
class ColumnRenameStage(BaseStage):
    """
    Renames DataFrame columns from source-specific names to standardized internal 
    naming conventions using a key-value mapping.
    """
    
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None
            
        # rename_map example: {"ORD_ID": "order_id", "CUST_NM": "customer_name"}
        rename_map = self.params.get("rename_map", {})
        
        if not rename_map:
            self.logger.warning("No rename map provided for ColumnRenameStage.")
            return df

        self.logger.info(f"🏷️ Renaming {len(rename_map)} columns.")
        
        for old_name, new_name in rename_map.items():
            if old_name in df.columns:
                df = df.withColumnRenamed(old_name, new_name)
                
        return df