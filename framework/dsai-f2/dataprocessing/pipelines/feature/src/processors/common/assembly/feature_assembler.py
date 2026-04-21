from functools import reduce
from pyspark.sql import DataFrame

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("feature_assembler")
class FeatureAssembler(FeatureBaseStage):
    """
    THE JOINER: merges multiple feature DataFrames into one.
    """

    def process(self, df: DataFrame) -> DataFrame:
        """
        Since previous stages already transform SAME df,
        we typically don't need multiple dfs.

        But if your design stores feature dfs in context,
        we retrieve them here.
        """

        try:
            # 🔥 Get join key
            join_keys = self.get_param("entity_id", "sku_id")

            if isinstance(join_keys, str):
                join_keys = [join_keys]

            # 🔥 Get feature dfs from context (if used)
            feature_dfs = getattr(self.context, "feature_dfs", None)

            # ✅ CASE 1: No multiple dfs → just pass df
            if not feature_dfs:
                self.log_info(
                    "No separate feature DataFrames found — skipping assembly."
                )
                return df

            if len(feature_dfs) == 1:
                return feature_dfs[0]

            self.log_info(
                f"Assembling {len(feature_dfs)} feature DataFrames "
                f"on keys: {join_keys}"
            )

            # ✅ Merge all dfs
            assembled_df = reduce(
                lambda df1, df2: df1.join(
                    df2, on=join_keys, how="left"
                ),
                feature_dfs
            )

            self.log_info(
                f"Assembly completed. Final columns: {len(assembled_df.columns)}"
            )

            return assembled_df

        except Exception as e:
            self.log_error(f"FeatureAssembler failed: {str(e)}")
            raise