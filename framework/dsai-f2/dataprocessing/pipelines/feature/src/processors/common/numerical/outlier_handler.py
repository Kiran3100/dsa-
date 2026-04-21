from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("outlier_handler")
class OutlierHandler(FeatureBaseStage):

    def process(self, df: DataFrame) -> DataFrame:

        routing = getattr(self.context, "column_routing", {})
        columns = self.get_param("columns") or routing.get("numerical", [])
        method = self.get_param("method", "iqr")
        iqr_mult = self.get_param("iqr_multiplier", 1.5)
        z_thresh = self.get_param("zscore_threshold", 3.0)

        if not columns:
            self.log_warning("No columns — skipping OutlierHandler.")
            return df

        existing = [c for c in columns if c in df.columns]

        if not existing:
            self.log_warning("No valid columns found — skipping.")
            return df

        self.log_info(f"Handling outliers using [{method}]")

        try:
            if method == "iqr":
                df = self._apply_iqr(df, existing, iqr_mult)
            elif method == "zscore":
                df = self._apply_zscore(df, existing, z_thresh)

            return df

        except Exception as e:
            self.log_error(f"OutlierHandler failed: {str(e)}")
            raise

    def _apply_iqr(self, df: DataFrame, columns: list, multiplier: float) -> DataFrame:

        # ✅ OPTIONAL: sample to reduce memory pressure
        df_sample = df.sample(fraction=0.3) if df.count() > 1_000_000 else df

        # ✅ Compute all quantiles in one go
        quantiles = {
            col: df_sample.approxQuantile(col, [0.25, 0.75], 0.1)
            for col in columns
        }

        for col, q in quantiles.items():
            if len(q) < 2:
                continue

            q1, q3 = q
            iqr = q3 - q1
            lower = q1 - multiplier * iqr
            upper = q3 + multiplier * iqr

            self.log_info(f"{col}: [{lower:.2f}, {upper:.2f}]")

            df = df.withColumn(
                col,
                F.when(F.col(col) < lower, lower)
                 .when(F.col(col) > upper, upper)
                 .otherwise(F.col(col))
            )

        return df

    def _apply_zscore(self, df: DataFrame, columns: list, threshold: float) -> DataFrame:

        stats = df.select([
            F.mean(c).alias(f"{c}_mean") for c in columns
        ] + [
            F.stddev(c).alias(f"{c}_std") for c in columns
        ]).collect()[0].asDict()

        for col in columns:
            mean_val = stats.get(f"{col}_mean")
            std_val = stats.get(f"{col}_std")

            if not std_val or std_val == 0:
                continue

            lower = mean_val - threshold * std_val
            upper = mean_val + threshold * std_val

            df = df.withColumn(
                col,
                F.when(F.col(col) < lower, lower)
                 .when(F.col(col) > upper, upper)
                 .otherwise(F.col(col))
            )

        return df