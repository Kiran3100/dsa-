"""
Mandatory Field Validation — Optimized Version

Fixes:
- ❌ Removes per-column .count() (multiple full scans)
- ✅ Uses single-pass aggregation
- ✅ Memory efficient for large datasets
- ✅ Supports fail/warn behavior
"""

from pyspark.sql import DataFrame
from pyspark.sql.functions import col, sum as _sum

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("mandatory_field_validation")
class MandatoryFieldValidationStage(BaseStage):
    """
    Ensures mandatory columns do not contain NULL values.
    Optimized to use single-pass aggregation instead of per-column scans.
    """

    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None

        mandatory_cols = self.params.get("mandatory_columns", [])
        action = self.params.get("action", "fail")

        if not mandatory_cols:
            self.logger.warning("No mandatory columns configured — skipping validation.")
            return df

        # ── Step 1: Filter only existing columns ─────────────────────────────
        existing_cols = [c for c in mandatory_cols if c in df.columns]

        if not existing_cols:
            self.logger.warning("None of the mandatory columns exist in DataFrame.")
            return df

        try:
            # ── Step 2: SINGLE PASS null count (FIXED) ───────────────────────
            null_counts_row = df.select([
                _sum(col(c).isNull().cast("int")).alias(c)
                for c in existing_cols
            ]).collect()[0]

            null_counts = {c: null_counts_row[c] for c in existing_cols}

        except Exception as e:
            self.logger.error(f"Null validation computation failed: {str(e)}")
            raise

        # ── Step 3: Check for violations ─────────────────────────────────────
        errors_found = False

        for c, null_count in null_counts.items():
            if null_count and null_count > 0:
                msg = f"❌ Mandatory column '{c}' has {null_count} NULL records!"

                if action == "fail":
                    self.logger.error(msg)
                    errors_found = True
                else:
                    self.logger.warning(msg)

        # ── Step 4: Fail if required ─────────────────────────────────────────
        if errors_found and action == "fail":
            raise ValueError("Mandatory field validation failed.")

        return df