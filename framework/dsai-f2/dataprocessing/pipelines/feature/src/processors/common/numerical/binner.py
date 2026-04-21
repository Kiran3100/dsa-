"""
Numerical Binner — Task 2

Discretizes continuous columns into categorical buckets.
Uses Spark MLlib Bucketizer for distributed bucketing.

YAML config example:
    - name: "numerical_binner"
      type: "binner"
      params:
        column: "list_price"
        splits: [0, 50, 150, 500, 999999]
        labels: ["BUDGET", "MID", "PREMIUM", "LUXURY"]
"""

from pyspark.sql import DataFrame
from pyspark.ml.feature import Bucketizer
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("binner")
class NumericalBinner(FeatureBaseStage):
    """
    Bins a continuous numerical column into discrete labeled buckets.
    Output column: {input_col}_bucket
    """

    def process(self, df: DataFrame) -> DataFrame:

        column  = self.get_param("column")
        splits  = self.get_param("splits")
        labels  = self.get_param("labels", [])

        if not column:
            self.log_warning("Binner: 'column' param missing — skipping.")
            return df

        if not splits:
            self.log_warning(f"Binner: 'splits' param missing for '{column}' — skipping.")
            return df

        if column not in df.columns:
            self.log_warning(f"Binner: column '{column}' not in DataFrame — skipping.")
            return df

        output_col = f"{column}_bucket"
        self.log_info(
            f"Binning '{column}' into {len(splits)-1} buckets → '{output_col}'"
        )

        try:
            bucketizer = Bucketizer(
                splits=splits,
                inputCol=column,
                outputCol=output_col,
                handleInvalid="keep"  # nulls go to extra bucket
            )
            df = bucketizer.transform(df)

            # If labels provided, map bucket index → label string
            if labels and len(labels) == len(splits) - 1:
                mapping = {float(i): label for i, label in enumerate(labels)}
                mapping_expr = F.create_map(
                    *[F.lit(x) for pair in mapping.items() for x in pair]
                )
                df = df.withColumn(output_col, mapping_expr[F.col(output_col)])
                self.log_info(f"Applied labels: {labels}")

            self.log_info(f"✅ Binning complete for '{column}'")
            return df

        except Exception as e:
            self.log_error(f"Binning failed for '{column}': {str(e)}")
            raise