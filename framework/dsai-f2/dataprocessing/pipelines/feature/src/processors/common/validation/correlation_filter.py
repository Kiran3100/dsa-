"""
Correlation Filter — Task 5 (Validation)

Removes highly correlated numerical features to reduce multicollinearity.
Keeps the first column of each correlated pair, drops the second.

Threshold default: 0.95 (columns with |correlation| > 0.95 are redundant)

YAML config example:
    - name: "correlation_filter"
      type: "correlation_filter"
      params:
        threshold: 0.95
        columns: ["list_price", "current_price", "new_price", "final_price"]
"""

from pyspark.sql import DataFrame
from pyspark.ml.stat import Correlation
from pyspark.ml.feature import VectorAssembler

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("correlation_filter")
class CorrelationFilter(FeatureBaseStage):
    """
    Computes Pearson correlation matrix and drops redundant columns.
    Reads numerical columns from context.column_routing or YAML params.
    """

    def process(self, df: DataFrame) -> DataFrame:

        routing   = getattr(self.context, "column_routing", {})
        columns   = self.get_param("columns") or routing.get("numerical", [])
        threshold = self.get_param("threshold", 0.95)

        if not columns:
            self.log_warning("CorrelationFilter: no columns found — skipping.")
            return df

        # Only keep numerical columns that exist in df
        num_types = {"double", "float", "int", "bigint", "long"}
        existing = [
            c for c in columns
            if c in df.columns and dict(df.dtypes).get(c) in num_types
        ]

        if len(existing) < 2:
            self.log_info(
                "CorrelationFilter: need at least 2 numerical columns — skipping."
            )
            return df

        self.log_info(
            f"Computing correlation matrix for {len(existing)} columns "
            f"| threshold: {threshold}"
        )

        try:
            # Assemble into vector for correlation computation
            vec_col   = "_corr_features_vec"
            assembler = VectorAssembler(
                inputCols=existing,
                outputCol=vec_col,
                handleInvalid="skip"
            )
            assembled_df = assembler.transform(df)

            # Compute Pearson correlation matrix
            matrix     = Correlation.corr(assembled_df, vec_col).collect()[0][0]
            corr_array = matrix.toArray()

            # Find columns to drop
            cols_to_drop = set()
            for i in range(len(existing)):
                for j in range(i + 1, len(existing)):
                    corr_val = abs(corr_array[i][j])
                    if corr_val > threshold:
                        # Keep col i, drop col j
                        cols_to_drop.add(existing[j])
                        self.log_info(
                            f"  High correlation: '{existing[i]}' ↔ '{existing[j]}' "
                            f"= {corr_val:.4f} → dropping '{existing[j]}'"
                        )

            if not cols_to_drop:
                self.log_info(
                    f"✅ No highly correlated columns found above {threshold}."
                )
                return df

            self.log_info(
                f"✅ Dropping {len(cols_to_drop)} correlated columns: "
                f"{list(cols_to_drop)}"
            )
            return df.drop(*list(cols_to_drop))

        except Exception as e:
            self.log_error(f"CorrelationFilter failed: {str(e)}")
            raise