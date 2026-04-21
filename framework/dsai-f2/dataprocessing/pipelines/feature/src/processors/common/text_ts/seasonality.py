"""
Seasonality Encoder — Task 4
==============================
Encodes cyclical time features using Sin/Cos Fourier transformation.
Prevents the model from treating Dec(12) and Jan(1) as far apart.

WHY SIN/COS ENCODING:
  month=1 (Jan) and month=12 (Dec) are adjacent in a year cycle,
  but numerically 1 and 12 are far apart.
  sin(2π × 1/12) ≈ sin(2π × 13/12) → model sees them as close ✅

Output columns: {col}_sin, {col}_cos

FIX APPLIED:
  get_param("features") uses "or" fallback — base class only
  accepts single arg; second default arg is silently ignored.

YAML config example:
    - name: seasonality_encoder
      type: seasonality_encoder

seasonality_encoder:
  features:
    - column: "order_submitted_date_month"
      period: 12
    - column: "order_submitted_date_day_of_week"
      period: 7
    - column: "order_submitted_date_hour"
      period: 24
"""

import math
from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("seasonality_encoder")
class SeasonalityEncoder(FeatureBaseStage):
    """
    Applies Sin/Cos Fourier encoding to cyclical numerical features.
    Each feature needs a period (12 for months, 7 for days, 24 for hours).
    Auto-detects DateExtractor output columns if no features configured.
    """

    # Known periods for auto-detection
    DEFAULT_PERIODS = {
        "month":       12,
        "day":         31,
        "hour":        24,
        "day_of_week": 7,
        "quarter":     4,
    }

    def process(self, df: DataFrame) -> DataFrame:

        # "or" fallback — consistent with all framework processors
        features = self.get_param("features") or []

        # If not explicitly defined — auto-detect from DateExtractor output cols
        if not features:
            features = self._auto_detect_features(df)

        if not features:
            self.log_warning("SeasonalityEncoder: no cyclical features found — skipping.")
            return df

        self.log_info(
            f"SeasonalityEncoder: applying Sin/Cos encoding to {len(features)} features ..."
        )

        try:
            for feat in features:
                col    = feat.get("column")
                period = feat.get("period")

                if not col or not period:
                    self.log_warning(f"  Skipping invalid feature config: {feat}")
                    continue

                if col not in df.columns:
                    self.log_warning(f"  Column '{col}' not found — skipping.")
                    continue

                coeff = 2 * math.pi / float(period)

                df = df.withColumn(
                    f"{col}_sin",
                    F.sin(F.col(col).cast("double") * F.lit(coeff))
                )
                df = df.withColumn(
                    f"{col}_cos",
                    F.cos(F.col(col).cast("double") * F.lit(coeff))
                )

                self.log_info(
                    f"  ✅ '{col}' (period={period}) → {col}_sin, {col}_cos"
                )

            return df

        except Exception as e:
            self.log_error(f"SeasonalityEncoder failed: {str(e)}")
            raise

    def _auto_detect_features(self, df: DataFrame) -> list:
        """
        Auto-detects cyclical columns created by DateExtractor
        by matching column suffixes against known periods.
        """
        detected = []
        for col_name in df.columns:
            for suffix, period in self.DEFAULT_PERIODS.items():
                if col_name.endswith(f"_{suffix}"):
                    detected.append({"column": col_name, "period": period})
                    break
        if detected:
            self.log_info(f"  Auto-detected {len(detected)} cyclical features: {[f['column'] for f in detected]}")
        return detected