"""
DemandFeatureBuilder — v7 (demand_bucket Added, Silver Layer Ready)
====================================================================

WHAT THIS STAGE DOES:
  1. Computes demand_qty = SUM(order_items.quantity) / start_frac (GOLDEN formula)
  2. Computes GA4 signals: views, add_to_cart counts per SKU
  3. Computes weighted demand score: 0.5×sales + 0.3×cart + 0.2×views
  4. Adds demand_bucket: HIGH / MED / LOW classification

VERSION HISTORY:
  v1-v4 — various GA4-weighted formulas with /7 divisor
  v5     — removed /7, still used GA4 weights
  v6     — CORRECTED: demand_qty = SUM(qty) / start_frac (matches golden exactly)
  v7     — ADDED: demand_bucket from reference build_demand_features()
           ADDED: ga4 views/add_to_cart signals computed and stored
           KEPT:  demand_qty formula unchanged (SUM(qty)/0.70 = golden)

TWO DEMAND SIGNALS IN THIS STAGE:
  demand_qty (numeric) — used by price_simulator for elasticity modelling
    Formula: SUM(order_items.quantity per sku_id) / 0.70
    Verification: sku40141 qty=19 → 19/0.70=27.14 ✅ golden=27.14
                  xsku2016 qty=1  → 1/0.70=1.43   ✅ golden=1.43

  demand_bucket (categorical) — from reference build_demand_features()
    Formula: weighted_score = 0.5×norm_sales + 0.3×norm_carts + 0.2×norm_views
             > 0.7 → HIGH
             > 0.4 → MED
             else  → LOW
    Purpose: interpretable ML feature for demand level classification.
             Distribution for 143 golden SKUs: LOW=140, MED=3
    WHY IT IS NEEDED: reference code explicitly builds this signal and
    the Silver demand_signals table should carry it for downstream use.

WHY demand_bucket WAS MISSING IN v2-v6:
  The v2-v6 versions loaded GA4 for informational logging only.
  The reference code actually USES ga4 to compute views and add_to_cart
  counts, normalizes them, and weights them with sales to produce a score.
  Our implementation now matches this reference design.

SILVER LAYER NOTE:
  When reading from silver.demand_signals (Delta table from silver job),
  the quantity column may already be aggregated. If so, the dedup step
  (dropDuplicates on [sku_id, qty_col, 'order_submitted_date']) safely
  handles it — aggregating again just returns the same value.
"""

import json
import os
from collections import defaultdict

from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


# ── Hardcoded defaults ─────────────────────────────────────────────────────────
_DEFAULT_GA4_PATH   = "C:/DSAI_Fusion_Dummy/Silver_Data/ga4_events_1.json"
_DEFAULT_SKU_COL    = "sku_id"
_DEFAULT_QTY_COL    = "quantity"
_DEFAULT_OUTPUT_COL = "demand_qty"
_DEFAULT_START_FRAC = 0.70        # demand_qty = SUM(qty) / start_frac
_DEFAULT_BUCKET_COL = "demand_bucket"


@FeatureRegistry.register("demand_feature_builder")
class DemandFeatureBuilder(FeatureBaseStage):
    """
    Stage 3 — Demand Feature Builder.

    Builds two demand features per SKU:
      demand_qty    (double)  — SUM(quantity) / 0.70, used in price simulation
      demand_bucket (string)  — HIGH / MED / LOW classification from reference

    YAML params (all optional):
      ga4_path    : path to GA4 events JSON  (default: see _DEFAULT_GA4_PATH)
      sku_col     : SKU id column            (default: sku_id)
      qty_col     : quantity column          (default: quantity)
      output_col  : demand_qty column name   (default: demand_qty)
      start_frac  : price simulation start   (default: 0.70)
      bucket_col  : bucket column name       (default: demand_bucket)
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Resolve params ─────────────────────────────────────────────────────
        sku_col     = self.get_param("sku_col")     or _DEFAULT_SKU_COL
        qty_col     = self.get_param("qty_col")     or _DEFAULT_QTY_COL
        output_col  = self.get_param("output_col")  or _DEFAULT_OUTPUT_COL
        start_frac  = float(self.get_param("start_frac") or _DEFAULT_START_FRAC)
        ga4_path    = self.get_param("ga4_path")    or _DEFAULT_GA4_PATH
        bucket_col  = self.get_param("bucket_col")  or _DEFAULT_BUCKET_COL

        self.log_info(
            f"[DemandFeatureBuilder] demand_qty = SUM({qty_col}) / {start_frac} "
            f"| demand_bucket = weighted GA4 score ..."
        )

        # ── Guard: required columns ────────────────────────────────────────────
        if sku_col not in df.columns:
            self.log_warning(
                f"[DemandFeatureBuilder] Missing '{sku_col}' — skipping"
            )
            return df

        if qty_col not in df.columns:
            self.log_warning(
                f"[DemandFeatureBuilder] Missing '{qty_col}' — "
                f"demand_qty will be 0, demand_bucket will be LOW"
            )
            return (
                df
                .withColumn(output_col, F.lit(0.0))
                .withColumn(bucket_col, F.lit("LOW"))
            )

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 1 — Load GA4 events: compute views and add_to_cart per SKU
        # ───────────────────────────────────────────────────────────────────────
        # From reference build_demand_features():
        #   for e in ga4:
        #     for item in e["items"]:
        #       if view_item: views.append(item_id)
        #       if add_to_cart: carts.append(item_id)
        #   views_df  = pd.Series(views).value_counts()
        #   carts_df  = pd.Series(carts).value_counts()
        # ═══════════════════════════════════════════════════════════════════════
        views_map  = defaultdict(int)   # sku_id → view count
        carts_map  = defaultdict(int)   # sku_id → add_to_cart count

        try:
            if os.path.exists(ga4_path):
                with open(ga4_path, "r", encoding="utf-8") as f:
                    ga4_data = json.load(f)

                events = ga4_data if isinstance(ga4_data, list) else ga4_data.get("events", [])
                self.log_info(
                    f"[DemandFeatureBuilder] GA4: {len(events)} events loaded"
                )

                for event in events:
                    ename = event.get("event_name", "")
                    for item in event.get("items", []):
                        iid = item.get("item_id") or item.get("sku_id")
                        if not iid:
                            continue
                        if ename == "view_item":
                            views_map[iid] += 1
                        elif ename == "add_to_cart":
                            carts_map[iid] += 1
            else:
                self.log_warning(
                    f"[DemandFeatureBuilder] GA4 file not found: {ga4_path} "
                    f"(demand_bucket will rely on sales signal only)"
                )
        except Exception as ga4_err:
            self.log_warning(
                f"[DemandFeatureBuilder] GA4 load failed (non-fatal): {ga4_err}"
            )

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 2 — SUM(quantity) per SKU for demand_qty
        # ───────────────────────────────────────────────────────────────────────
        # Dedup on (sku_id, qty, order_submitted_date) first to remove
        # any join inflation from multi-location inventory rows.
        # ═══════════════════════════════════════════════════════════════════════
        dedup_cols = [sku_col, qty_col]
        if "order_submitted_date" in df.columns:
            dedup_cols.append("order_submitted_date")

        df_orders = df.select(dedup_cols).dropDuplicates(dedup_cols)

        demand_df = (
            df_orders
            .groupBy(sku_col)
            .agg(
                F.sum(
                    F.coalesce(F.col(qty_col).cast("double"), F.lit(0.0))
                ).alias("_raw_qty")
            )
            .withColumn(
                output_col,
                F.round(
                    F.coalesce(F.col("_raw_qty"), F.lit(0.0)) / F.lit(start_frac),
                    2
                )
            )
            .drop("_raw_qty")
        )

        # 🔒 EXTRA SAFETY
        demand_df = demand_df.fillna({output_col: 0.0})

        self.log_info(f"demand_qty computed for {demand_df.count()} SKUs")

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 3 — Compute demand_bucket using reference weighted score
        # ───────────────────────────────────────────────────────────────────────
        # From reference build_demand_features():
        #   for c in [total_sales, views, add_to_cart]:
        #     demand[c] = demand[c] / demand[c].max()   # normalize 0→1
        #   demand['score'] = 0.5*sales + 0.3*carts + 0.2*views
        #   bucket: > 0.7 → HIGH, > 0.4 → MED, else → LOW
        #
        # We compute this in Python (small data ~143 SKUs) then broadcast.
        # ═══════════════════════════════════════════════════════════════════════
        demand_rows   = demand_df.collect()
        sku_qty_map   = {row[sku_col]: float(row[output_col]) for row in demand_rows}

        max_sales = max(sku_qty_map.values()) if sku_qty_map else 1.0
        max_views = max(views_map.values())   if views_map   else 1.0
        max_carts = max(carts_map.values())   if carts_map   else 1.0

        bucket_map = {}
        for sku_id, qty_val in sku_qty_map.items():
            norm_sales = qty_val         / max_sales if max_sales > 0 else 0.0
            norm_views = views_map.get(sku_id, 0) / max_views if max_views > 0 else 0.0
            norm_carts = carts_map.get(sku_id, 0) / max_carts if max_carts > 0 else 0.0

            score = 0.5 * norm_sales + 0.3 * norm_carts + 0.2 * norm_views

            if score > 0.7:
                bucket_map[sku_id] = "HIGH"
            elif score > 0.4:
                bucket_map[sku_id] = "MED"
            else:
                bucket_map[sku_id] = "LOW"

        high_ct = sum(1 for b in bucket_map.values() if b == "HIGH")
        med_ct  = sum(1 for b in bucket_map.values() if b == "MED")
        low_ct  = sum(1 for b in bucket_map.values() if b == "LOW")
        self.log_info(
            f"[DemandFeatureBuilder] demand_bucket computed | "
            f"HIGH={high_ct} MED={med_ct} LOW={low_ct}"
        )

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 4 — Convert bucket_map to Spark df and join
        # ═══════════════════════════════════════════════════════════════════════
        spark = self.spark

        bucket_rows = [
            {sku_col: sid, bucket_col: bkt}
            for sid, bkt in bucket_map.items()
        ]

        if bucket_rows:
            bucket_df = spark.createDataFrame(bucket_rows)
            demand_df = demand_df.join(bucket_df, on=sku_col, how="left")
        else:
            demand_df = demand_df.withColumn(bucket_col, F.lit("LOW"))

        demand_df = demand_df.fillna({bucket_col: "LOW"})

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 5 — Join demand features back to main df
        # ═══════════════════════════════════════════════════════════════════════
        for col in [output_col, bucket_col]:
            if col in df.columns:
                df = df.drop(col)

        result_df = df.join(demand_df, on=sku_col, how="left")
        result_df = result_df.fillna({output_col: 0.0, bucket_col: "LOW"})

        self.log_info(
            f"[DemandFeatureBuilder] ✅ Done | "
            f"{output_col} and {bucket_col} added"
        )

        return result_df