"""
Window Aggregator — Task 2

Computes rolling time-window aggregations over numerical columns.
Used for demand trends, price rolling averages, inventory patterns.

Supported aggregations: avg, sum, min, max, count, stddev

YAML config example:
    - name: "demand_window_features"
      type: "window_aggregator"
      params:
        partition_by: "sku_id"
        order_by: "order_submitted_date"
        columns: ["quantity", "price"]
        aggregations: ["avg", "sum"]
        window_days: 7
"""

from pyspark.sql import DataFrame
from pyspark.sql import Window
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("window_aggregator")
class WindowAggregator(FeatureBaseStage):
    """
    Creates rolling window features over a time-based partition.
    Output columns: {agg}_{col}_last_{window_days}d
    """

    # Supported aggregation functions
    AGG_FUNCTIONS = {
        "avg":    F.avg,
        "sum":    F.sum,
        "min":    F.min,
        "max":    F.max,
        "count":  F.count,
        "stddev": F.stddev,
    }

    def process(self, df: DataFrame) -> DataFrame:

        partition_col  = self.get_param("partition_by", "sku_id")
        order_col      = self.get_param("order_by", "order_submitted_date")
        columns        = self.get_param("columns", [])
        aggregations   = self.get_param("aggregations", ["avg"])
        window_days    = self.get_param("window_days", 7)

        if not columns:
            self.log_warning("WindowAggregator: no columns specified — skipping.")
            return df

        if partition_col not in df.columns:
            self.log_warning(
                f"WindowAggregator: partition col '{partition_col}' not found — skipping."
            )
            return df

        if order_col not in df.columns:
            self.log_warning(
                f"WindowAggregator: order col '{order_col}' not found — skipping."
            )
            return df

        existing = [c for c in columns if c in df.columns]
        if not existing:
            self.log_warning("WindowAggregator: none of the columns exist — skipping.")
            return df

        self.log_info(
            f"Computing window aggregations | "
            f"partition: {partition_col} | order: {order_col} | "
            f"window: {window_days}d | cols: {existing}"
        )

        try:
            # Convert days to seconds for range-based window
            window_seconds = window_days * 86400

            # Build window spec using Unix timestamp for range window
            # If order_col is timestamp, convert to unix seconds first
            if dict(df.dtypes).get(order_col) in ("timestamp", "date"):
                ts_col = f"{order_col}_unix"
                df = df.withColumn(ts_col, F.unix_timestamp(F.col(order_col)))
                order_expr = ts_col
            else:
                order_expr = order_col

            window_spec = (
                Window
                .partitionBy(partition_col)
                .orderBy(F.col(order_expr).cast("long"))
                .rangeBetween(-window_seconds, 0)
            )

            # Apply each aggregation to each column
            for col in existing:
                for agg_name in aggregations:

                    agg_fn = self.AGG_FUNCTIONS.get(agg_name)
                    if agg_fn is None:
                        self.log_warning(
                            f"Unknown aggregation '{agg_name}' — skipping."
                        )
                        continue

                    out_col = f"{agg_name}_{col}_last_{window_days}d"
                    df = df.withColumn(out_col, agg_fn(F.col(col)).over(window_spec))
                    self.log_info(f"  ✅ {out_col}")

            # Drop temp unix timestamp col if created
            if f"{order_col}_unix" in df.columns:
                df = df.drop(f"{order_col}_unix")

            self.log_info(f"✅ Window aggregation complete.")
            return df

        except Exception as e:
            self.log_error(f"WindowAggregator failed: {str(e)}")
            raise