from pyspark.sql import DataFrame, Window
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("frequency_encoder")
class FrequencyEncoder(FeatureBaseStage):

    def process(self, df: DataFrame) -> DataFrame:

        cardinality = getattr(self.context, "cardinality_routing", {})
        columns = self.get_param("columns") or cardinality.get("high", [])

        if not columns:
            return df

        existing = [c for c in columns if c in df.columns]

        if not existing:
            return df

        self.log_info(f"Frequency encoding {len(existing)} columns: {existing}")

        try:
            total_count = df.count()

            for col in existing:

                # ❗ Skip high cardinal columns (important)
                distinct_count = df.select(col).distinct().count()
                if distinct_count > 1000:
                    self.log_warning(f"Skipping {col} (too high cardinality: {distinct_count})")
                    continue

                output_col = f"{col}_freq"

                window = Window.partitionBy(col)

                df = df.withColumn(
                    output_col,
                    F.count("*").over(window) / F.lit(total_count)
                )

                self.log_info(f"  ✅ '{col}' → '{output_col}'")

            return df

        except Exception as e:
            self.log_error(f"FrequencyEncoder failed: {str(e)}")
            raise