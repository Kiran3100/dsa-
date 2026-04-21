"""
Cardinality Check — Task 3

Scans categorical columns and classifies them as LOW or HIGH cardinality.
Stores result in context.cardinality_routing so downstream encoders
automatically choose the right encoding strategy.

LOW  cardinality (≤ threshold) → One-Hot Encoding
HIGH cardinality (> threshold) → Frequency / Hash Encoding

YAML config example:
    - name: "cardinality_check"
      type: "cardinality_check"
      params:
        threshold: 50
        columns: ["demand_bucket", "competitor_name", "pricing_strategy"]
"""

from pyspark.sql import DataFrame

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("cardinality_check")
class CardinalityCheck(FeatureBaseStage):
    """
    Classifies categorical columns into low/high cardinality buckets.
    Result stored in context.cardinality_routing for downstream encoders.
    Does NOT transform data — returns df as-is.
    """

    def process(self, df: DataFrame) -> DataFrame:

        # Get columns — prefer YAML params, fallback to routing
        routing   = getattr(self.context, "column_routing", {})
        columns   = self.get_param("columns") or routing.get("categorical", [])
        threshold = self.get_param("threshold", 50)

        if not columns:
            self.log_warning("CardinalityCheck: no columns found — skipping.")
            return df

        existing = [c for c in columns if c in df.columns]

        if not existing:
            self.log_warning("CardinalityCheck: none of the columns exist — skipping.")
            return df

        self.log_info(
            f"Checking cardinality for {len(existing)} columns "
            f"| threshold: {threshold}"
        )

        low_cardinality  = []
        high_cardinality = []

        for col in existing:
            unique_count = df.select(col).distinct().count()

            if unique_count <= threshold:
                low_cardinality.append(col)
                self.log_info(
                    f"  [{col}] → LOW  cardinality ({unique_count} unique) → OHE"
                )
            else:
                high_cardinality.append(col)
                self.log_warning(
                    f"  [{col}] → HIGH cardinality ({unique_count} unique) "
                    f"→ Frequency/Hash Encoding"
                )

        # Store in context for downstream encoders
        self.context.cardinality_routing = {
            "low":  low_cardinality,
            "high": high_cardinality
        }

        self.log_info(
            f"✅ Cardinality check complete | "
            f"LOW: {low_cardinality} | HIGH: {high_cardinality}"
        )

        # Does NOT transform data
        return df