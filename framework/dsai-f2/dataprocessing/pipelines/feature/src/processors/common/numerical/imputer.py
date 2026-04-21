"""
Numerical Imputer — Optimized Version

Fixes:
- ❌ Removes per-column .count() (causing multiple full scans)
- ✅ Uses single-pass aggregation for null detection
- ✅ Avoids unnecessary computation
- ✅ Memory-safe for large datasets
"""

from pyspark.sql import DataFrame
from pyspark.sql.functions import col, sum as _sum
from pyspark.ml.feature import Imputer

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("numerical_imputer")
class NumericalImputer(FeatureBaseStage):
    """
    Efficient numerical imputer using single-pass null detection.
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Step 1: Get columns ──────────────────────────────────────────────
        routing = getattr(self.context, "column_routing", {})
        columns = self.get_param("columns") or routing.get("numerical", [])
        strategy = self.get_param("strategy", "mean")

        if not columns:
            self.log_warning("No numerical columns found — skipping imputer.")
            return df

        # ── Step 2: Filter existing columns only ─────────────────────────────
        existing = [c for c in columns if c in df.columns]

        if not existing:
            self.log_warning("No valid numerical columns present in DataFrame.")
            return df

        # ── Step 3: SINGLE PASS null count (FIXED) ───────────────────────────
        try:
            null_counts_row = df.select([
                _sum(col(c).isNull().cast("int")).alias(c)
                for c in existing
            ]).collect()[0]

            null_counts = {c: null_counts_row[c] for c in existing}

        except Exception as e:
            self.log_error(f"Null count computation failed: {str(e)}")
            raise

        # ── Step 4: Identify columns with nulls ──────────────────────────────
        cols_with_nulls = [c for c, n in null_counts.items() if n and n > 0]

        if not cols_with_nulls:
            self.log_info("No nulls found in numerical columns — skipping imputer.")
            return df

        self.log_info(
            f"Imputing {len(cols_with_nulls)} columns "
            f"using [{strategy}]: {cols_with_nulls}"
        )

        # ── Step 5: Apply Spark ML Imputer ───────────────────────────────────
        output_cols = [f"{c}_imputed" for c in cols_with_nulls]

        try:
            imputer = Imputer(
                inputCols=cols_with_nulls,
                outputCols=output_cols,
                strategy=strategy
            )

            model = imputer.fit(df)
            df = model.transform(df)

            # ── Step 6: Replace original columns ─────────────────────────────
            for orig, imputed in zip(cols_with_nulls, output_cols):
                df = df.drop(orig).withColumnRenamed(imputed, orig)

            self.log_info(f"✅ Imputation complete for: {cols_with_nulls}")
            return df

        except Exception as e:
            self.log_error(f"Imputation failed: {str(e)}")
            raise