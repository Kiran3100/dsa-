from itertools import chain
from pyspark.sql import DataFrame
from pyspark.sql.functions import create_map, lit
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("lookup_enrichment")
class LookupEnrichmentStage(BaseStage):
    """
    Enriches data using a static lookup map provided in the config.
    Useful for small translations (e.g., Status Codes to Labels).
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        target_col = self.params.get("column")
        lookup_map = self.params.get("map", {}) # {"IN": "India", "US": "USA"}
        
        if not lookup_map: return df

        self.logger.info(f"🔍 Applying lookup on column: {target_col}")
        
        # Convert dictionary to Spark map
        mapping_expr = create_map([lit(x) for x in chain(*lookup_map.items())])
        return df.withColumn(target_col, mapping_expr[df[target_col]])