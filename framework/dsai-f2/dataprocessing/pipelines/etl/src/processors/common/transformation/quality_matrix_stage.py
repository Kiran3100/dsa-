# =============================================================
# src/processors/common/transform/quality_metrics_stage.py
# -------------------------------------------------------------
# Computes and logs data quality metrics for the current
# DataFrame. This is an OBSERVABILITY stage — it never
# modifies or filters rows. It emits metrics to the logger
# (and optionally to a metrics store via ExecutionTracker).
#
# Supported metrics (configured via stage_params)
# ------------------------------------------------
# row_count        – total number of rows
# null_count       – per-column null / empty-string counts
# duplicate_count  – number of fully duplicate rows
#
# Config (stage_params.quality_metrics in pipeline YAML)
# -------------------------------------------------------
# stage_params:
#   quality_metrics:
#     metrics:
#       - row_count
#       - null_count
#       - duplicate_count
#     sample_ratio: 0.1      # fraction used for null/dup checks
#                            # set to 1.0 for full scan (slower)
# =============================================================

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("quality_metrics")
class QualityMetricsStage(BaseStage):
    """
    Non-destructive quality gate: computes metrics and logs
    them. Pipeline execution continues regardless of outcome.

    To fail the pipeline on quality violations, promote this
    to a quality_gate stage (Silver layer concern).
    """

    def execute(self, df: DataFrame) -> DataFrame:
        params: dict = (
            self.context.config
                .get("stage_params", {})
                .get("quality_metrics", {})
        )

        enabled_metrics: list = params.get("metrics", ["row_count"])
        sample_ratio: float   = float(params.get("sample_ratio", 0.1))

        self.logger.info("📊 Running quality metrics check...")
        self.logger.info(f"   Metrics   : {enabled_metrics}")
        self.logger.info(f"   Sample    : {sample_ratio * 100:.0f}% of rows")

        # ── 1. Row count (always full scan — cheap operation) ─────
        total_rows = df.count()
        self.logger.info(f"   ✔ row_count        : {total_rows:,}")

        if total_rows == 0:
            self.logger.warning("⚠️  DataFrame is EMPTY — downstream stages may fail.")
            return df

        # ── Sample for heavier checks ─────────────────────────────
        if sample_ratio < 1.0:
            sample_df = df.sample(withReplacement=False, fraction=sample_ratio, seed=42)
            sample_size = sample_df.count()
            self.logger.info(f"   Sample size used  : {sample_size:,} rows")
        else:
            sample_df  = df
            sample_size = total_rows

        # ── 2. Null / empty-string count per column ───────────────
        if "null_count" in enabled_metrics:
            self.logger.info("   Null counts per column:")
            null_exprs = [
                F.sum(
                    (F.col(c).isNull() | (F.col(c).cast("string") == ""))
                    .cast("integer")
                ).alias(c)
                for c in sample_df.columns
            ]
            null_counts = sample_df.select(null_exprs).collect()[0].asDict()

            for col_name, cnt in null_counts.items():
                pct = (cnt / sample_size * 100) if sample_size > 0 else 0
                flag = "⚠️ " if pct > 20 else "  "
                self.logger.info(
                    f"   {flag}  {col_name:<35} nulls={cnt:>6,}  ({pct:.1f}%)"
                )

        # ── 3. Duplicate row count ────────────────────────────────
        if "duplicate_count" in enabled_metrics:
            distinct_rows  = sample_df.distinct().count()
            duplicate_rows = sample_size - distinct_rows
            dup_pct        = (duplicate_rows / sample_size * 100) if sample_size else 0
            flag = "⚠️ " if dup_pct > 10 else "  "
            self.logger.info(
                f"   {flag} duplicate_count    : "
                f"{duplicate_rows:,}  ({dup_pct:.1f}% of sample)"
            )

        self.logger.info("✅ Quality metrics complete — DataFrame unchanged.")

        # ── Attach metrics to ExecutionTracker if available ───────
        try:
            tracker = self.context.execution_tracker
            if tracker and hasattr(tracker, "log_metrics"):
                tracker.log_metrics({
                    "row_count": total_rows,
                    "sample_ratio": sample_ratio,
                })
        except Exception:
            pass  # metrics store is best-effort; never block the pipeline

        return df   # ← always pass through unchanged