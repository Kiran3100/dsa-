from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("join_dimension")
class JoinDimensionStage(BaseStage):
    """
    Combines the main DataFrame with a dimension table.
    
    Configuration (YAML):
        dimension_tag (str): The alias/tag of the dimension to join.
        join_on (list): Column(s) to join on.
        join_type (str): inner, left, right, outer. Default: 'left'.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        dim_tag = self.params.get("dimension_tag")
        join_on = self.params.get("join_on", [])
        join_type = self.params.get("join_type", "left")

        # In production, dimensions are often pre-loaded into a dictionary
        dim_df = self.context.get_dimension(dim_tag)
        
        if dim_df:
            self.logger.info(f"🔗 Joining with {dim_tag} on {join_on} ({join_type})")
            return df.join(dim_df, on=join_on, how=join_type)
        
        self.logger.warning(f"⚠️ Dimension '{dim_tag}' not found. Skipping join.")
        return df