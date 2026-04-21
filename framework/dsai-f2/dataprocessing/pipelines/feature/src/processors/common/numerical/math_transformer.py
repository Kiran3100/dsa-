"""
Math Transformer — Task 2

Applies mathematical transformations to reduce skewness
in numerical columns before model training.

Supported methods: log, sqrt, cbrt, abs, square, box_cox_approx

YAML config example:
    - name: "price_log_transform"
      type: "math_transformer"
      params:
        columns: ["list_price", "total_inventory", "demand_qty"]
        method: "log"
"""

from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("math_transformer")
class MathTransformer(FeatureBaseStage):
    """
    Applies log/sqrt/other transforms to reduce skewness.
    Reads column list from YAML params or context.column_routing.
    Output columns: {col}_{method} (original kept intact).
    """

    def process(self, df: DataFrame) -> DataFrame:

        # Get columns — prefer YAML params, fallback to routing
        routing = getattr(self.context, "column_routing", {})
        columns = self.get_param("columns") or routing.get("numerical", [])
        method  = self.get_param("method", "log")

        if not columns:
            self.log_warning("MathTransformer: no columns found — skipping.")
            return df

        # Only process columns that exist in df
        existing = [c for c in columns if c in df.columns]

        if not existing:
            self.log_warning("MathTransformer: none of the columns exist in df — skipping.")
            return df

        self.log_info(
            f"Applying [{method}] transform to {len(existing)} columns: {existing}"
        )

        try:
            for col in existing:
                out_col = f"{col}_{method}"

                if method == "log":
                    # log1p = log(x+1) — safe for zero values
                    df = df.withColumn(out_col, F.log1p(F.col(col)))

                elif method == "sqrt":
                    # Safe sqrt — only for non-negative values
                    df = df.withColumn(
                        out_col,
                        F.sqrt(F.when(F.col(col) >= 0, F.col(col)).otherwise(F.lit(0)))
                    )

                elif method == "cbrt":
                    # Cube root — handles negative values too
                    df = df.withColumn(out_col, F.cbrt(F.col(col)))

                elif method == "abs":
                    df = df.withColumn(out_col, F.abs(F.col(col)))

                elif method == "square":
                    df = df.withColumn(out_col, F.col(col) ** 2)

                elif method == "box_cox_approx":
                    # Approximate Box-Cox using log1p (lambda=0 case)
                    df = df.withColumn(
                        out_col,
                        F.log1p(
                            F.when(F.col(col) >= 0, F.col(col)).otherwise(F.lit(0))
                        )
                    )

                else:
                    self.log_warning(f"Unknown method '{method}' — skipping '{col}'.")
                    continue

                self.log_info(f"  ✅ {col} → {out_col}")

            return df

        except Exception as e:
            self.log_error(f"MathTransformer failed: {str(e)}")
            raise