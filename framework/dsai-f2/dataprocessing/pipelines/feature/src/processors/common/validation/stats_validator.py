"""
StatsValidator — Data Quality Validation Stage

Validates numerical columns for:
  - Minimum row count
  - Null percentage per column
  - Skewness per column

DEFENSIVE DESIGN:
  If df is None (called before any data-producing stage),
  the stage logs a warning and returns df unchanged (None).
  The feature_executor will skip this stage result if it detects None.

  HOWEVER — the correct architecture is that this stage should never
  receive None. Ensure base_config.yaml has NO stages: block.
  All stages must be defined in pricing_feature_pipeline.yaml starting
  with silver_reader_stage as Stage 0.
"""

from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("stats_validator")
class StatsValidator(FeatureBaseStage):
    """
    Stage: stats_validator

    Runs data quality checks on numerical columns.
    Skips gracefully when no data is available.

    YAML params:
      columns        : list of column names to validate (default: from data_type_router)
      max_null_pct   : max allowed null percentage per column (default: 10.0)
      max_skewness   : max allowed absolute skewness per column (default: 5.0)
      min_row_count  : minimum required row count (default: 1)
      fail_on_breach : raise error on breach instead of warning (default: false)
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Defensive None handling ───────────────────────────────────────────
        # If df is None, this stage was called before any data-producing stage.
        # This happens when base_config.yaml incorrectly defines a stages: block
        # that places data_health_check before silver_reader_stage.
        # FIX: Remove stages: from base_config.yaml. This guard is belt+suspenders.
        if df is None:
            self.log_warning(
                "StatsValidator: received None DataFrame — "
                "no data to validate. Returning None (stage will be skipped by executor)."
            )
            # Return None — feature_executor will handle this.
            # NOTE: feature_executor should be configured to SKIP stages that
            # return None when input was also None, not raise ValueError.
            # See feature_executor.py skip_if_no_input logic.
            return None

        routing        = getattr(self.context, "column_routing", {})
        columns        = self.get_param("columns") or routing.get("numerical", [])
        max_null_pct   = self.get_param("max_null_pct",   10.0)
        max_skewness   = self.get_param("max_skewness",    5.0)
        min_row_count  = self.get_param("min_row_count",     1)
        fail_on_breach = self.get_param("fail_on_breach", False)

        self.log_info("Running data quality validation...")

        breaches = []

        try:
            # ── Row count (single pass) ───────────────────────────────────────
            total_rows = df.count()

            if total_rows < min_row_count:
                msg = f"Row count {total_rows} < minimum {min_row_count}"
                breaches.append(msg)
                self.log_warning(f"  ❌ {msg}")
            else:
                self.log_info(f"  ✅ Row count: {total_rows}")

            # ── Column filter ─────────────────────────────────────────────────
            existing = [c for c in columns if c in df.columns]

            if not existing:
                self.log_warning("  No target columns found — skipping null/skew checks.")
                return df

            # ── Null counts (single Spark pass, not one per column) ───────────
            null_exprs = [
                F.sum(F.when(F.col(c).isNull(), 1).otherwise(0)).alias(c)
                for c in existing
            ]
            null_counts = df.select(*null_exprs).collect()[0].asDict()

            for col in existing:
                null_count = null_counts.get(col, 0)
                null_pct = (null_count / total_rows * 100) if total_rows > 0 else 0.0

                if null_pct > max_null_pct:
                    msg = f"'{col}' null%={null_pct:.1f}% > {max_null_pct}%"
                    breaches.append(msg)
                    self.log_warning(f"  ❌ {msg}")
                else:
                    self.log_info(f"  ✅ '{col}' null%={null_pct:.1f}%")

            # ── Skewness (single Spark pass) ──────────────────────────────────
            skew_exprs = [F.skewness(F.col(c)).alias(c) for c in existing]
            skew_row   = df.select(*skew_exprs).collect()[0].asDict()

            for col in existing:
                skewness = skew_row.get(col)
                if skewness is None:
                    continue
                skewness = abs(skewness)
                if skewness > max_skewness:
                    msg = f"'{col}' skewness={skewness:.2f} > {max_skewness}"
                    breaches.append(msg)
                    self.log_warning(f"  ⚠ {msg}")
                else:
                    self.log_info(f"  ✅ '{col}' skewness={skewness:.2f}")

            # ── Final verdict ─────────────────────────────────────────────────
            if breaches:
                self.log_warning(
                    f"⚠ {len(breaches)} validation breach(es): {breaches}"
                )
                if fail_on_breach:
                    raise ValueError(
                        f"StatsValidator: {len(breaches)} breach(es): {breaches}"
                    )
            else:
                self.log_info("✅ All validation checks passed.")

            return df

        except Exception as e:
            self.log_error(f"StatsValidator failed: {str(e)}")
            raise