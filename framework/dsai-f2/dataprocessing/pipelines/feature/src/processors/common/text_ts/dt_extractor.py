"""
Date/Time Extractor — Task 4
=============================
Extracts temporal features from timestamp/date columns.
Useful for capturing seasonal patterns, day-of-week effects, etc.

Output columns per timestamp col:
    {col}_year, {col}_month, {col}_day, {col}_hour,
    {col}_day_of_week, {col}_is_weekend, {col}_quarter

FIX APPLIED:
  get_param("columns") uses "or" fallback pattern — base class only
  accepts single arg; second default arg is silently ignored.

YAML config example:
    - name: dt_extractor
      type: dt_extractor

dt_extractor:
  columns: ["order_submitted_date", "creation_date"]
"""

from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


_DEFAULT_COLUMNS = ["order_submitted_date", "creation_date"]


@FeatureRegistry.register("dt_extractor")
class DateExtractor(FeatureBaseStage):
    """
    Extracts year, month, day, hour, day_of_week, is_weekend, quarter
    from timestamp or date columns. Original column is kept intact.
    """

    def process(self, df: DataFrame) -> DataFrame:

        # "or" fallback — consistent with all framework processors
        routing = getattr(self.context, "column_routing", {})
        columns = self.get_param("columns") or routing.get("text_ts", []) or _DEFAULT_COLUMNS

        if not columns:
            self.log_warning("DateExtractor: no columns configured — skipping.")
            return df

        # Only process timestamp/date columns that actually exist in df
        ts_types = {"timestamp", "date"}
        existing = [
            c for c in columns
            if c in df.columns and dict(df.dtypes).get(c) in ts_types
        ]

        skipped = [c for c in columns if c not in df.columns]
        wrong_type = [
            c for c in columns
            if c in df.columns and dict(df.dtypes).get(c) not in ts_types
        ]

        if skipped:
            self.log_warning(f"  DateExtractor: columns not found in df: {skipped}")
        if wrong_type:
            self.log_warning(f"  DateExtractor: columns are not timestamp/date type: {wrong_type}")

        if not existing:
            self.log_warning("DateExtractor: no valid timestamp/date columns — skipping.")
            return df

        self.log_info(
            f"DateExtractor: extracting datetime features from {len(existing)} columns: {existing}"
        )

        try:
            for col in existing:
                p = f"{col}_"   # prefix for output columns
                df = (
                    df
                    .withColumn(f"{p}year",        F.year(F.col(col)))
                    .withColumn(f"{p}month",       F.month(F.col(col)))
                    .withColumn(f"{p}day",         F.dayofmonth(F.col(col)))
                    .withColumn(f"{p}hour",        F.hour(F.col(col)))
                    .withColumn(f"{p}day_of_week", F.dayofweek(F.col(col)))
                    .withColumn(f"{p}quarter",     F.quarter(F.col(col)))
                    .withColumn(
                        f"{p}is_weekend",
                        F.when(F.dayofweek(F.col(col)).isin([1, 7]), 1).otherwise(0)
                    )
                )
                self.log_info(
                    f"  ✅ '{col}' → "
                    f"{p}year, {p}month, {p}day, {p}hour, "
                    f"{p}day_of_week, {p}quarter, {p}is_weekend"
                )

            return df

        except Exception as e:
            self.log_error(f"DateExtractor failed: {str(e)}")
            raise