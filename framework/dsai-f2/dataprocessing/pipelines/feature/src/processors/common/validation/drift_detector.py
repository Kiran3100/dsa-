"""
Drift Detector — Task 5 (Validation)

Detects statistical drift between current batch data and a reference baseline.
Alerts when data distribution has shifted significantly.

Methods supported:
    ks_test  — Kolmogorov-Smirnov test (distribution shape)
    psi      — Population Stability Index (industry standard for credit/pricing)
    mean_std — Simple mean/std shift detection

YAML config example:
    - name: "drift_detector"
      type: "drift_detector"
      params:
        method: "psi"
        columns: ["list_price", "total_inventory", "demand_qty"]
        psi_threshold: 0.2
        reference_path: "D:/DSAI_Fusion_Dummy_Gold/baseline/pricing"
        reference_format: "delta"
"""

from pyspark.sql import DataFrame
import pyspark.sql.functions as F
import math

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("drift_detector")
class DriftDetector(FeatureBaseStage):
    """
    Compares current batch statistics against a reference baseline.
    Logs warnings when drift is detected — does NOT drop or modify data.
    Returns df unchanged (drift detection is observability only).
    """

    def process(self, df: DataFrame) -> DataFrame:

        routing          = getattr(self.context, "column_routing", {})
        columns          = self.get_param("columns") or routing.get("numerical", [])
        method           = self.get_param("method", "mean_std")
        psi_threshold    = self.get_param("psi_threshold", 0.2)
        reference_path   = self.get_param("reference_path")
        reference_format = self.get_param("reference_format", "delta")

        if not columns:
            self.log_warning("DriftDetector: no columns found — skipping.")
            return df

        existing = [c for c in columns if c in df.columns]

        if not existing:
            self.log_warning("DriftDetector: none of the columns exist — skipping.")
            return df

        # Load reference baseline if path provided
        ref_df = None
        if reference_path:
            try:
                if reference_format == "csv":
                    ref_df = (
                        self.spark.read
                        .option("header", "true")
                        .option("inferSchema", "true")
                        .csv(reference_path)
                    )
                elif reference_format == "parquet":
                    ref_df = self.spark.read.parquet(reference_path)
                else:
                    ref_df = self.spark.read.format("delta").load(reference_path)
                self.log_info(f"Reference baseline loaded from: {reference_path}")
            except Exception as e:
                self.log_warning(
                    f"Could not load reference baseline: {str(e)} "
                    f"— running stats-only mode"
                )

        self.log_info(
            f"Running drift detection [{method}] on {len(existing)} columns"
        )

        try:
            if method == "mean_std" or ref_df is None:
                self._check_mean_std(df, existing)
            elif method == "psi":
                self._check_psi(df, ref_df, existing, psi_threshold)
            elif method == "ks_test":
                self._check_ks(df, ref_df, existing)
            else:
                self.log_warning(f"Unknown drift method '{method}' — using mean_std.")
                self._check_mean_std(df, existing)

            # Drift detection never modifies data
            return df

        except Exception as e:
            self.log_error(f"DriftDetector failed: {str(e)}")
            # Non-fatal — return df unchanged
            return df

    def _check_mean_std(self, df: DataFrame, columns: list):
        """Log current mean/std for each column as drift baseline."""
        self.log_info("  [mean_std] Current batch statistics:")
        for col in columns:
            stats = df.select(
                F.mean(F.col(col)).alias("mean"),
                F.stddev(F.col(col)).alias("std"),
                F.min(F.col(col)).alias("min"),
                F.max(F.col(col)).alias("max")
            ).collect()[0]
            self.log_info(
                f"    {col}: mean={stats['mean']:.4f} | "
                f"std={stats['std']:.4f} | "
                f"min={stats['min']:.4f} | max={stats['max']:.4f}"
            )

    def _check_psi(
        self,
        df: DataFrame,
        ref_df: DataFrame,
        columns: list,
        threshold: float
    ):
        """
        Population Stability Index:
        PSI < 0.1  → No drift
        PSI 0.1-0.2 → Slight drift
        PSI > 0.2  → Significant drift — alert!
        """
        self.log_info("  [PSI] Computing Population Stability Index:")
        num_bins = 10

        for col in columns:
            if col not in ref_df.columns:
                self.log_warning(f"    '{col}' not in reference — skipping PSI.")
                continue

            try:
                # Get bin edges from reference distribution
                quantiles = ref_df.approxQuantile(
                    col,
                    [i / num_bins for i in range(num_bins + 1)],
                    0.01
                )
                quantiles = sorted(set(quantiles))

                if len(quantiles) < 2:
                    continue

                # Count rows per bin for reference and current
                ref_total = ref_df.count()
                cur_total = df.count()

                psi = 0.0
                for i in range(len(quantiles) - 1):
                    low  = quantiles[i]
                    high = quantiles[i + 1]

                    ref_pct = ref_df.filter(
                        (F.col(col) >= low) & (F.col(col) < high)
                    ).count() / ref_total

                    cur_pct = df.filter(
                        (F.col(col) >= low) & (F.col(col) < high)
                    ).count() / cur_total

                    # Avoid log(0)
                    ref_pct = max(ref_pct, 0.0001)
                    cur_pct = max(cur_pct, 0.0001)

                    psi += (cur_pct - ref_pct) * math.log(cur_pct / ref_pct)

                status = (
                    "✅ STABLE" if psi < 0.1
                    else "⚠ SLIGHT DRIFT" if psi < threshold
                    else "🚨 SIGNIFICANT DRIFT"
                )
                self.log_info(f"    {col}: PSI={psi:.4f} → {status}")

            except Exception as e:
                self.log_warning(f"    PSI failed for '{col}': {str(e)}")

    def _check_ks(self, df: DataFrame, ref_df: DataFrame, columns: list):
        """Simple KS-test approximation using quantile comparison."""
        self.log_info("  [KS] Kolmogorov-Smirnov quantile comparison:")
        quantile_points = [0.1, 0.25, 0.5, 0.75, 0.9]

        for col in columns:
            if col not in ref_df.columns:
                continue
            try:
                cur_q = df.approxQuantile(col, quantile_points, 0.01)
                ref_q = ref_df.approxQuantile(col, quantile_points, 0.01)

                max_diff = max(abs(c - r) for c, r in zip(cur_q, ref_q))
                status   = "✅ STABLE" if max_diff < 10 else "⚠ DRIFT DETECTED"
                self.log_info(
                    f"    {col}: max quantile diff={max_diff:.4f} → {status}"
                )
            except Exception as e:
                self.log_warning(f"    KS failed for '{col}': {str(e)}")