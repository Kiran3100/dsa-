# src/processors/custom/pricing_use_case/price_simulator.py

import json
import os
import tempfile

import pandas as pd
from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


_DEFAULT_GROUP_BY    = "sku_id"
_DEFAULT_PRICE_COL   = "price"
_DEFAULT_COMP_COL    = "competitor_price"
_DEFAULT_INV_COL     = "inventory_level"
_DEFAULT_DIFF_COL    = "price_diff_pct"
_DEFAULT_DEMAND_COL  = "demand_qty"
_DEFAULT_START_FRAC  = 0.70
_DEFAULT_STEP_PCT    = 0.1225
_DEFAULT_N_ROWS      = 8
_DEFAULT_FILTER_NULL = True

# ── Output column order (golden schema) ───────────────────────────────────────
_OUTPUT_COLS = [
    _DEFAULT_GROUP_BY,
    _DEFAULT_PRICE_COL,
    _DEFAULT_COMP_COL,
    _DEFAULT_INV_COL,
    _DEFAULT_DIFF_COL,
    _DEFAULT_DEMAND_COL,
]


def _trim_to_output_cols(
    df: DataFrame,
    group_by: str,
    price_col: str,
    comp_price_col: str,
    inventory_col: str,
    diff_pct_col: str,
    demand_col: str,
) -> DataFrame:
    """
    Trims a Spark DataFrame to exactly the 6 golden output columns.
    Any missing column is added as NULL with the appropriate type.
    Used in all fallback / early-return paths to guarantee schema consistency.
    """
    output_cols = [group_by, price_col, comp_price_col, inventory_col, diff_pct_col, demand_col]
    existing    = set(df.columns)
    numeric     = {price_col, comp_price_col, inventory_col, diff_pct_col, demand_col}

    select_exprs = []
    for col in output_cols:
        if col in existing:
            select_exprs.append(F.col(col))
        elif col in numeric:
            select_exprs.append(F.lit(None).cast("double").alias(col))
        else:
            select_exprs.append(F.lit(None).cast("string").alias(col))

    return df.select(*select_exprs)


@FeatureRegistry.register("price_simulator")
class PriceSimulator(FeatureBaseStage):
    """
    Stage 8 — Price Simulator (v13).

    Generates N linearly-spaced simulated price rows per SKU for ML training.

    KEY DESIGN CHANGE (v13 vs v12):
    ─────────────────────────────────────────────────────────────────────────
    Previous versions re-read raw CSVs independently in pandas, which caused
    two data-divergence bugs:

      BUG A — Wrong SKU count (483 vs expected 143):
        The pandas re-read used products.csv (957 raw SKUs) bypassing all the
        upstream deduplication and filtering that stages 1-7 already did.
        The upstream Spark df entering this stage already has the correct
        257 deduplicated SKUs, and after competitor join the correct 143-245
        matched SKUs. Re-reading from scratch undoes all that work.

      BUG B — competitor_price always NULL (0 SKUs matched):
        The pandas re-read tried to find the competitor price column by name
        from a fixed candidate list that did not match the actual JSON field
        name. The CompetitorFeatureBuilder (Stage 5) had already resolved
        this correctly and put competitor_price into the upstream df. By
        ignoring the upstream df we threw away that correct data.

    FIX: Use the upstream df (already fully enriched by stages 1-7) as the
    pandas source instead of re-reading raw files. This gives us the correct
    SKU set, the correct competitor prices, and the correct demand values —
    exactly matching the golden training schema.

    The NDJSON temp-file + cache().count() pattern from v12 is preserved to
    avoid SparkFileNotFoundException (lazy evaluation / file deleted too early).

    Output schema (always exactly 6 columns):
        sku_id, price, competitor_price, inventory_level, price_diff_pct, demand_qty
    """

    def process(self, df: DataFrame) -> DataFrame:

        group_by       = self.get_param("group_by")       or _DEFAULT_GROUP_BY
        price_col      = self.get_param("price_col")      or _DEFAULT_PRICE_COL
        comp_price_col = self.get_param("comp_price_col") or _DEFAULT_COMP_COL
        inventory_col  = self.get_param("inventory_col")  or _DEFAULT_INV_COL
        diff_pct_col   = self.get_param("diff_pct_col")   or _DEFAULT_DIFF_COL
        demand_col     = self.get_param("demand_col")     or _DEFAULT_DEMAND_COL
        start_frac     = float(self.get_param("sim_price_start") or _DEFAULT_START_FRAC)
        step_pct       = float(self.get_param("sim_price_step")  or _DEFAULT_STEP_PCT)
        n_rows         = int(self.get_param("sim_rows")          or _DEFAULT_N_ROWS)
        filter_nulls   = self.get_param("filter_nulls")
        if filter_nulls is None:
            filter_nulls = _DEFAULT_FILTER_NULL

        self.log_info(
            f"[PriceSimulator] Generating {n_rows} rows/SKU "
            f"(start={start_frac}, step={step_pct}, LINEAR) ..."
        )

        try:
            # ── STEP 1 ────────────────────────────────────────────────────────
            # Collect the upstream df (already enriched by stages 1-7) into
            # pandas. This gives us the correct SKU set with competitor_price,
            # inventory_level and demand_qty already computed correctly.
            #
            # The upstream df at this point has exactly 6 columns (after
            # column_selector stage): sku_id, price, competitor_price,
            # inventory_level, price_diff_pct, demand_qty.
            #
            # We only need the core 6 columns — select them defensively
            # so this still works even if column_selector is removed/changed.
            needed_cols = [group_by, price_col, comp_price_col,
                           inventory_col, diff_pct_col, demand_col]
            available   = [c for c in needed_cols if c in df.columns]
            missing     = [c for c in needed_cols if c not in df.columns]

            if missing:
                self.log_warning(
                    f"[PriceSimulator] Missing columns in upstream df: {missing} — "
                    f"will be filled with NULL in output."
                )

            self.log_info(
                f"[PriceSimulator] Collecting upstream df → pandas "
                f"({df.count()} rows, cols: {available}) ..."
            )

            # Collect only the available columns to pandas
            pandas_df = df.select(*available).toPandas()

            # Cast numeric columns
            for col in [price_col, comp_price_col, inventory_col, diff_pct_col, demand_col]:
                if col in pandas_df.columns:
                    pandas_df[col] = pd.to_numeric(pandas_df[col], errors="coerce")

            # Add any missing columns as NaN
            for col in missing:
                pandas_df[col] = float("nan")

            self.log_info(
                f"[PriceSimulator]   Upstream df collected: "
                f"{len(pandas_df)} rows | "
                f"competitor_price non-null: {pandas_df[comp_price_col].notna().sum()} SKUs | "
                f"price_diff_pct non-null: {pandas_df[diff_pct_col].notna().sum()} SKUs"
            )

            # ── STEP 2 ────────────────────────────────────────────────────────
            # Deduplicate: one row per SKU (sort price ASC, keep first)
            pandas_df = (
                pandas_df
                .sort_values(by=price_col, ascending=True, na_position="last")
                .drop_duplicates(subset=[group_by], keep="first")
                .reset_index(drop=True)
            )
            self.log_info(f"  After dedup: {len(pandas_df)} unique SKUs")

            # ── STEP 3 ────────────────────────────────────────────────────────
            # Filter: only require price + inventory_level + demand_qty.
            # competitor_price and price_diff_pct are optional — SKUs without
            # competitor data still produce valid training rows (cols = NULL),
            # matching the golden training schema.
            if filter_nulls:
                mask = (
                    pandas_df[price_col].notna() &
                    pandas_df[inventory_col].notna() &
                    pandas_df[demand_col].notna()
                )
                pandas_df = pandas_df[mask].reset_index(drop=True)

            complete_count = len(pandas_df)
            self.log_info(f"  After null filter: {complete_count} SKUs with complete data")

            if complete_count == 0:
                self.log_warning("  No complete SKUs — returning trimmed df.")
                return _trim_to_output_cols(
                    df, group_by, price_col, comp_price_col,
                    inventory_col, diff_pct_col, demand_col
                )

            # ── STEP 4 ────────────────────────────────────────────────────────
            # Simulate N price rows per SKU.
            #
            # GOLDEN FORMULA:
            #   base_sim = round(list_price × start_frac, 2)
            #   step     = base_sim × step_pct          ← intentionally unrounded
            #   price_n  = round(base_sim + n × step, 2)
            #   demand_n = round(base_demand × base_sim / price_n, 2)
            #
            # competitor_price, inventory_level and price_diff_pct are held
            # constant across all N rows for a given SKU (they are static
            # features, not simulated).
            self.log_info(f"  Generating {complete_count * n_rows} simulation rows ...")
            simulated = []

            for _, row in pandas_df.iterrows():
                sku_id      = row[group_by]
                list_price  = row[price_col]
                comp_price  = row.get(comp_price_col)
                inv_level   = row[inventory_col]
                diff_pct    = row.get(diff_pct_col)
                base_demand = row[demand_col]

                if pd.isna(list_price) or pd.isna(base_demand) or list_price <= 0:
                    continue

                base_sim = round(float(list_price) * start_frac, 2)
                step     = base_sim * step_pct  # deliberately unrounded

                for n in range(n_rows):
                    sim_price = round(base_sim + n * step, 2)
                    if sim_price <= 0:
                        continue
                    sim_demand = round(float(base_demand) * base_sim / sim_price, 2)

                    # Competitor fields: hold constant across all N rows.
                    # Keep NULL when not available (no competitor data for SKU).
                    sim_comp = None if (comp_price is None or pd.isna(comp_price)) \
                               else round(float(comp_price), 2)
                    sim_diff = None if (diff_pct is None or pd.isna(diff_pct)) \
                               else round(float(diff_pct), 2)

                    simulated.append({
                        group_by:       str(sku_id),
                        price_col:      sim_price,
                        comp_price_col: sim_comp,
                        inventory_col:  round(float(inv_level), 2),
                        diff_pct_col:   sim_diff,
                        demand_col:     sim_demand,
                    })

            self.log_info(f"  {len(simulated)} simulation rows generated")

            if not simulated:
                self.log_warning("  No simulation rows — returning trimmed df.")
                return _trim_to_output_cols(
                    df, group_by, price_col, comp_price_col,
                    inventory_col, diff_pct_col, demand_col
                )

            # ── STEP 5 ────────────────────────────────────────────────────────
            # Write NDJSON to a temp file (pure Python, zero Spark).
            # delete=False: we manage deletion manually AFTER Spark materializes.
            tmp_file = tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False, encoding="utf-8"
            )
            for rec in simulated:
                tmp_file.write(json.dumps(rec) + "\n")
            tmp_path = tmp_file.name
            tmp_file.close()
            self.log_info(f"  NDJSON written: {tmp_path}")

            # ── STEP 6 ────────────────────────────────────────────────────────
            # spark.read.json() — builds a LAZY DAG, file NOT read yet.
            result_df = self.spark.read.json(tmp_path)

            # ── STEP 7 ────────────────────────────────────────────────────────
            # Enforce golden column order + types. Still LAZY.
            result_df = result_df.select(
                F.col(group_by).cast("string"),
                F.round(F.col(price_col).cast("double"),      2).alias(price_col),
                F.round(F.col(comp_price_col).cast("double"), 2).alias(comp_price_col),
                F.round(F.col(inventory_col).cast("double"),  2).alias(inventory_col),
                F.round(F.col(diff_pct_col).cast("double"),   2).alias(diff_pct_col),
                F.round(F.col(demand_col).cast("double"),     2).alias(demand_col),
            )

            # ── STEP 8 ────────────────────────────────────────────────────────
            # cache() + count() forces Spark to fully read the NDJSON file and
            # pull all rows into executor memory RIGHT NOW (first real ACTION).
            # After count() returns, Spark holds the data in cache and will
            # NEVER go back to read the file again — safe to delete.
            result_df.cache()
            final_count = result_df.count()  # ← actual file read happens here

            # ── STEP 9 ────────────────────────────────────────────────────────
            # File is fully in Spark cache — safe to delete from disk now.
            try:
                os.unlink(tmp_path)
                self.log_info("  Temp NDJSON deleted ✅")
            except Exception as del_err:
                self.log_warning(f"  Temp file delete failed (non-fatal): {del_err}")

            self.log_info(
                f"[PriceSimulator] ✅ Done | {final_count} rows "
                f"({final_count // n_rows if n_rows else '?'} SKUs × {n_rows} price points)"
            )

            return result_df

        except Exception as e:
            self.log_error(f"[PriceSimulator] failed: {str(e)}")
            raise