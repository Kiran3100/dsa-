"""
Reads data from Delta Lake.
"""
from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("delta_reader_stage")
class DeltaReaderStage(BaseStage):
    """
    Ingests data from a Delta table.
    Params:
        delta_config (dict): Reading details like path, version, timestamp AS of.
    """
    def execute(self, df: DataFrame = None) -> DataFrame:
        # Ingestion is usually the first stage, so df is often None
        
        # We need to correctly get path. 
        # Source configs typically come from self.params 
        # But wait, looking at config yaml:
        
        delta_params = self.params.get("delta_config", {})
        path = delta_params.get("path")
        
        # If no explicit config inside stage params, it might fall back to source block
        if not path:
           path = self.context.config.get("source", {}).get("path")
           
        self.logger.info(f"🔌 Delta Ingestion: Reading from path {path}")
        
        reader = self.context.spark.read.format("delta")
        
        # Apply options if any
        options = delta_params.get("options", {})
        for key, value in options.items():
            reader = reader.option(key, value)
            
        return reader.load(path)
