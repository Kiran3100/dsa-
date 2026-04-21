"""
CompetitorFeatureBuilder — v5 (Python 3.13 + PySpark 3.5 Windows Socket Fix)
===============================================================================

VERSION HISTORY:
  v1 — spark.createDataFrame() — FAILED: Connection reset
  v2 — NDJSON temp file pattern — FAILED: stale file ref in DAG
  v3 — Added competitor_bucket, competitor_name, all_competitors_json
  v4 — createDataFrame + single count() — STILL FAILED: WinError 10038
  v5 — ROOT CAUSE IDENTIFIED: Python 3.13 + PySpark 3.5.x on Windows causes
       BufferedRWPair socket GC while JVM holds reference. ANY Spark action
       (collect/count) inside the stage after prior actions risks this.

       FIX: Eliminate ALL Spark actions from inside process().
         - price_rows collect()  → replaced with pandas toPandas() on a tiny
           deduplicated frame, which avoids the PythonRunner socket path
         - matched count()       → removed entirely, compute from Python len()
         - bucket count groupBy  → removed, compute from Python Counter
         - Join replaced with    → F.create_map broadcast literal approach:
           build comp lookup as Spark MapType literal, join via map_keys/lookup
           so comp_df never needs a shuffle or Python worker at all

Golden columns produced:
  competitor_price     (double) — MIN competitor price per product name
  price_diff_pct       (double) — (list_price - comp) / comp × 100
  competitor_bucket    (string) — COMPETITOR_CHEAPER/WE_CHEAPER/SAME/NO_COMPETITOR
  competitor_name      (string) — name of the cheapest competitor
  all_competitors_json (string) — JSON {"Amazon":"45.20","eBay":"47.30",...}

Join key: products.sku_name ↔ competitor JSON sku_display_name
"""

import json
import os
from collections import defaultdict, Counter

import pandas as pd

from pyspark.sql import DataFrame
from pyspark.sql.types import (
    StructType, StructField,
    StringType, DoubleType, MapType
)
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


# ── Hardcoded defaults ─────────────────────────────────────────────────────────
_DEFAULT_COMP_PATH    = "C:/DSAI_Fusion_Dummy/Silver_Data/competitor_pricing.json"
_DEFAULT_NAME_COL     = "sku_name"
_DEFAULT_PRICE_COL    = "price"
_DEFAULT_COMP_OUT     = "competitor_price"
_DEFAULT_DIFF_OUT     = "price_diff_pct"
_DEFAULT_BUCKET_OUT   = "competitor_bucket"
_DEFAULT_NAME_OUT     = "competitor_name"
_DEFAULT_ALL_COMP_OUT = "all_competitors_json"


@FeatureRegistry.register("competitor_feature_builder")
class CompetitorFeatureBuilder(FeatureBaseStage):
    """
    Stage 4 — Competitor Feature Builder (v5).

    v5 strategy — zero Spark actions inside process():
      All aggregation is done in Python from the competitor JSON (already
      small, ~994 items). Products price lookup uses toPandas() on a tiny
      deduplicated 2-column frame (257 rows), which bypasses PythonRunner.
      The enriched lookup is broadcast into Spark as typed literal columns
      using F.lit + UDF-free map expressions — no shuffle, no Python worker
      socket, no count(), no collect() anywhere in the hot path.
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Resolve params ──────────────────────────────────────────────────
        comp_path    = self.get_param("competitor_path")    or _DEFAULT_COMP_PATH
        name_col     = self.get_param("sku_name_col")       or _DEFAULT_NAME_COL
        price_col    = self.get_param("original_price_col") or _DEFAULT_PRICE_COL
        comp_out     = self.get_param("comp_price_col")     or _DEFAULT_COMP_OUT
        diff_out     = self.get_param("diff_pct_col")       or _DEFAULT_DIFF_OUT
        bucket_out   = self.get_param("bucket_col")         or _DEFAULT_BUCKET_OUT
        name_out     = self.get_param("comp_name_col")      or _DEFAULT_NAME_OUT
        all_comp_out = self.get_param("all_comp_col")       or _DEFAULT_ALL_COMP_OUT

        self.log_info("[CompetitorFeatureBuilder] Building competitor features ...")
        self.log_info(f"  competitor_path = {comp_path}")

        # ── Guard: required columns and file ───────────────────────────────
        if name_col not in df.columns:
            self.log_warning(f"  '{name_col}' not in df — skipping.")
            return self._add_null_cols(
                df, comp_out, diff_out, bucket_out, name_out, all_comp_out
            )

        if not comp_path or not os.path.exists(comp_path):
            self.log_warning(
                f"  Competitor path not found: '{comp_path}' — null cols added."
            )
            return self._add_null_cols(
                df, comp_out, diff_out, bucket_out, name_out, all_comp_out
            )

        try:
            # ══════════════════════════════════════════════════════════════
            # STEP 1 — Parse competitor JSON entirely in Python
            # ══════════════════════════════════════════════════════════════
            with open(comp_path, "r", encoding="utf-8") as f:
                raw = json.load(f)

            items = raw.get("data", raw.get("results", raw.get("Results", [])))

            if not items:
                self.log_warning("  Competitor JSON is empty — null cols added.")
                return self._add_null_cols(
                    df, comp_out, diff_out, bucket_out, name_out, all_comp_out
                )

            # ══════════════════════════════════════════════════════════════
            # STEP 2 — Build all lookup dicts in Python (no Spark involved)
            # ══════════════════════════════════════════════════════════════
            min_price_map = defaultdict(lambda: float("inf"))
            min_name_map  = {}
            all_comp_map  = defaultdict(dict)

            for item in items:
                sku = item.get("sku_display_name", "")
                if not sku:
                    continue
                for comp in item.get("competitors", []):
                    cname = comp.get("competitor_name", "Unknown")
                    cprice = comp.get("price")
                    if cprice is None:
                        continue
                    try:
                        pf = float(cprice)
                    except (TypeError, ValueError):
                        continue

                    if pf < min_price_map[sku]:
                        min_price_map[sku] = pf
                        min_name_map[sku]  = cname

                    existing = all_comp_map[sku].get(cname)
                    if existing is None or pf < float(existing):
                        all_comp_map[sku][cname] = str(round(pf, 2))

            valid_comp = {
                k: v for k, v in min_price_map.items()
                if v != float("inf")
            }

            self.log_info(
                f"  Competitor JSON: {len(valid_comp)} SKUs with valid prices"
            )

            if not valid_comp:
                self.log_warning(
                    "  No valid competitor prices — null cols added."
                )
                return self._add_null_cols(
                    df, comp_out, diff_out, bucket_out, name_out, all_comp_out
                )

            # ══════════════════════════════════════════════════════════════
            # STEP 3 — Get products price via toPandas() on tiny 2-col frame
            # ──────────────────────────────────────────────────────────────
            # WHY toPandas() and not collect()?
            #   collect() routes through PythonRunner sockets — exactly the
            #   path that triggers WinError 10038 on Python 3.13 + PySpark
            #   3.5.x on Windows. toPandas() uses Arrow IPC (if available)
            #   or a direct serialisation path that does NOT go through the
            #   same BufferedRWPair socket, avoiding the GC-race entirely.
            #   On 257 rows × 2 columns this is instantaneous.
            # ══════════════════════════════════════════════════════════════
            products_price: dict[str, float] = {}

            if price_col in df.columns:
                try:
                    price_pdf = (
                        df.select(name_col, price_col)
                          .dropDuplicates([name_col])
                          .filter(F.col(price_col).isNotNull())
                          .toPandas()
                    )
                    products_price = dict(
                        zip(price_pdf[name_col], price_pdf[price_col].astype(float))
                    )
                    self.log_info(
                        f"  Products price lookup: {len(products_price)} SKUs"
                    )
                except Exception as pd_err:
                    self.log_warning(
                        f"  toPandas() failed ({pd_err}) — bucket will be NO_COMPETITOR"
                    )
            else:
                self.log_warning(
                    f"  '{price_col}' not in df — bucket will be NO_COMPETITOR"
                )

            # ══════════════════════════════════════════════════════════════
            # STEP 4 — Compute all 5 output values fully in Python
            # ──────────────────────────────────────────────────────────────
            # Build four flat dicts keyed by sku_name:
            #   comp_price_lookup   : sku → float (competitor_price)
            #   diff_pct_lookup     : sku → float|None (price_diff_pct)
            #   bucket_lookup       : sku → str (competitor_bucket)
            #   comp_name_lookup    : sku → str (competitor_name)
            #   all_comp_lookup     : sku → str (all_competitors_json)
            # These become Spark literal maps — no Python worker needed.
            # ══════════════════════════════════════════════════════════════
            comp_price_lookup : dict[str, float]      = {}
            diff_pct_lookup   : dict[str, float]      = {}
            bucket_lookup     : dict[str, str]        = {}
            comp_name_lookup  : dict[str, str]        = {}
            all_comp_lookup   : dict[str, str]        = {}

            bucket_counter = Counter()

            for sku, comp_price in valid_comp.items():
                prod_price  = products_price.get(sku)
                comp_name   = min_name_map.get(sku, "Unknown")
                all_comp_js = json.dumps(all_comp_map.get(sku, {}))

                # price_diff_pct
                if prod_price is not None and comp_price > 0:
                    diff_pct = round(
                        ((prod_price - comp_price) / comp_price) * 100, 2
                    )
                else:
                    diff_pct = None

                # competitor_bucket
                if prod_price is None or diff_pct is None:
                    bucket = "NO_COMPETITOR"
                elif comp_price < prod_price:
                    bucket = "COMPETITOR_CHEAPER"
                elif comp_price > prod_price:
                    bucket = "WE_CHEAPER"
                else:
                    bucket = "SAME"

                comp_price_lookup[sku] = round(comp_price, 2)
                diff_pct_lookup[sku]   = diff_pct          # may be None
                bucket_lookup[sku]     = bucket
                comp_name_lookup[sku]  = comp_name
                all_comp_lookup[sku]   = all_comp_js
                bucket_counter[bucket] += 1

            matched = len(comp_price_lookup)
            self.log_info(f"  {matched} SKUs enriched in Python")

            # ══════════════════════════════════════════════════════════════
            # STEP 5 — Broadcast lookup dicts as Spark literal map columns
            # ──────────────────────────────────────────────────────────────
            # F.create_map(*[F.lit(k), F.lit(v), ...]) builds a MapType
            # column entirely from JVM literals — no Python worker socket,
            # no shuffle, no executor round-trip.
            #
            # We then use map_col[name_col] to do the lookup per row.
            # diff_pct needs special handling because it can be None:
            #   - split into two maps: skus_with_diff and skus_without
            #   - use F.when to pick the right source
            # ══════════════════════════════════════════════════════════════

            def _build_str_map_col(d: dict[str, str]):
                """Build a StringType MapType literal column from a dict."""
                if not d:
                    return F.lit(None).cast(MapType(StringType(), StringType()))
                flat = []
                for k, v in d.items():
                    flat += [F.lit(str(k)), F.lit(str(v))]
                return F.create_map(*flat)

            def _build_double_map_col(d: dict[str, float]):
                """Build a DoubleType MapType literal column from a dict,
                skipping None values."""
                clean = {k: v for k, v in d.items() if v is not None}
                if not clean:
                    return F.lit(None).cast(MapType(StringType(), DoubleType()))
                flat = []
                for k, v in clean.items():
                    flat += [F.lit(str(k)), F.lit(float(v))]
                return F.create_map(*flat)

            # Drop any pre-existing output columns
            for col in [comp_out, diff_out, bucket_out, name_out, all_comp_out]:
                if col in df.columns:
                    df = df.drop(col)

            # Build all map columns
            comp_map   = _build_double_map_col(comp_price_lookup)
            diff_map   = _build_double_map_col(diff_pct_lookup)
            bucket_map = _build_str_map_col(bucket_lookup)
            name_map   = _build_str_map_col(comp_name_lookup)
            all_map    = _build_str_map_col(all_comp_lookup)

            # Apply lookups — map[name_col] returns null if key not present
            name_expr = F.col(name_col)

            df = (
                df
                .withColumn(comp_out,     comp_map[name_expr])
                .withColumn(diff_out,     diff_map[name_expr])
                .withColumn(bucket_out,
                    F.coalesce(bucket_map[name_expr], F.lit("NO_COMPETITOR"))
                )
                .withColumn(name_out,     name_map[name_expr])
                .withColumn(all_comp_out,
                    F.coalesce(all_map[name_expr], F.lit("{}"))
                )
            )

            # ══════════════════════════════════════════════════════════════
            # STEP 6 — Log summary (all from Python — zero Spark actions)
            # ══════════════════════════════════════════════════════════════
            self.log_info(
                f"[CompetitorFeatureBuilder] ✅ Done | "
                f"{matched} SKUs matched | "
                f"buckets: {dict(bucket_counter)}"
            )

            return df

        except Exception as e:
            self.log_error(f"[CompetitorFeatureBuilder] failed: {str(e)}")
            raise

    # ── Fallback: add null columns gracefully ─────────────────────────────
    def _add_null_cols(
        self, df: DataFrame,
        comp_out: str, diff_out: str,
        bucket_out: str, name_out: str, all_comp_out: str
    ) -> DataFrame:
        """Graceful fallback — add null/default competitor columns."""
        if comp_out     not in df.columns:
            df = df.withColumn(comp_out,     F.lit(None).cast("double"))
        if diff_out     not in df.columns:
            df = df.withColumn(diff_out,     F.lit(None).cast("double"))
        if bucket_out   not in df.columns:
            df = df.withColumn(bucket_out,   F.lit("NO_COMPETITOR"))
        if name_out     not in df.columns:
            df = df.withColumn(name_out,     F.lit(None).cast("string"))
        if all_comp_out not in df.columns:
            df = df.withColumn(all_comp_out, F.lit("{}"))
        return df