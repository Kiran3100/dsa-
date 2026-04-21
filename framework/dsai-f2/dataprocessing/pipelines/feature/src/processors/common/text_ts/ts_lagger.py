"""
Time Series Lagger — Task 4
=============================
Creates lag features by shifting a column value back N time steps.
Captures historical patterns: "what was the price/demand N days ago?"

WHY LAG FEATURES:
  ML models don't have memory. Lag features give the model historical context.
  price_lag_1  = price from 1 step ago  (yesterday's price)
  price_lag_7  = price from 7 steps ago (last week's price)
  price_lag_30 = price from 30 steps ago (last month's price)
  With these, the model can learn trends, seasonality, and momentum.

Output columns: {col}_lag_{n} for each lag n in lags list
Null values appear at the start of each partition (expected behavior — no history).

FIX APPLIED:
  All get_param() calls use "or" fallback pattern.
  Base class only accepts single arg; second default arg was silently ignored.

YAML config example:
    - name: ts_lagger
      type: ts_lagger

ts_lagger:
  partition_by: "sku_id"
  order_by: "order_submitted_date"
  columns: ["quantity", "price"]
  lags: [1, 7, 30]
"""

from pyspark.sql import DataFrame
from pyspark.sql import Window
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


_DEFAULT_PARTITION_COL = "sku_id"
_DEFAULT_ORDER_COL     = "order_submitted_date"
_DEFAULT_LAGS          = [1, 7, 30]


@FeatureRegistry.register("ts_lagger")
class TimeSeriesLagger(FeatureBaseStage):
    """
    Creates lag features for time-series columns using Spark Window functions.
    Output columns: {col}_lag_{n} for each configured lag value.
    """

    def process(self, df: DataFrame) -> DataFrame:

        # "or" fallback — consistent with all framework processors
        partition_col = self.get_param("partition_by") or _DEFAULT_PARTITION_COL
        order_col     = self.get_param("order_by")     or _DEFAULT_ORDER_COL
        lags          = self.get_param("lags")         or _DEFAULT_LAGS

        # Columns — prefer YAML, fallback to numerical routing
        columns = self.get_param("columns") or []
        if not columns:
            routing = getattr(self.context, "column_routing", {})
            columns = routing.get("numerical", [])

        if not columns:
            self.log_warning("TimeSeriesLagger: no columns configured — skipping.")
            return df

        # Validate required columns exist
        if partition_col not in df.columns:
            self.log_warning(
                f"TimeSeriesLagger: partition_col '{partition_col}' not in df — skipping."
            )
            return df

        if order_col not in df.columns:
            self.log_warning(
                f"TimeSeriesLagger: order_col '{order_col}' not in df — skipping."
            )
            return df

        existing = [c for c in columns if c in df.columns]
        missing  = [c for c in columns if c not in df.columns]

        if missing:
            self.log_warning(f"  TimeSeriesLagger: columns not found: {missing}")

        if not existing:
            self.log_warning("TimeSeriesLagger: none of the columns exist — skipping.")
            return df

        self.log_info(
            f"TimeSeriesLagger: creating lag features | "
            f"partition={partition_col} | order={order_col} | "
            f"cols={existing} | lags={lags}"
        )

        try:
            window_spec = (
                Window
                .partitionBy(partition_col)
                .orderBy(F.col(order_col))
            )

            created = []
            for col in existing:
                for lag_n in lags:
                    out_col = f"{col}_lag_{lag_n}"
                    df = df.withColumn(
                        out_col,
                        F.lag(F.col(col), lag_n).over(window_spec)
                    )
                    created.append(out_col)
                self.log_info(
                    f"  ✅ '{col}' → lags: {[f'{col}_lag_{n}' for n in lags]}"
                )

            self.log_info(
                f"TimeSeriesLagger ✅ Done | created {len(created)} lag features"
            )
            return df

        except Exception as e:
            self.log_error(f"TimeSeriesLagger failed: {str(e)}")
            raise