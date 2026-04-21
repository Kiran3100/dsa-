"""
Column Renamer & Column Selector — Pricing Use Case
====================================================
Two processors in one file.

FIX HISTORY:
  v2 — hardcoded defaults, YAML renames list format support
  v3 (THIS VERSION):
    - column_selector: updated _DEFAULT_COLUMNS to include new bucket columns
      from reference code (inventory_bucket, demand_bucket, competitor_bucket,
      competitor_name, all_competitors_json)
    - These new columns align the Gold output with the Silver layer design
      shown in the architecture diagram (silver.pricing_comp, silver.demand_signals)

PROCESSORS:
  1. ColumnRenamer  (@register "column_renamer")
     Renames columns via YAML config. Drops target col first if it
     already exists to prevent AMBIGUOUS_REFERENCE (list_price→price).

  2. ColumnSelector (@register "column_selector")
     Selects final list of columns. Skips missing cols with warning.
     Default columns now include bucket columns from reference code.
"""

from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


# ── Hardcoded defaults ─────────────────────────────────────────────────────────

# column_renamer: list_price → price (drops original products.price first)
_DEFAULT_RENAMES = [{"old": "list_price", "new": "price"}]

# column_selector: final Gold feature columns
# UPDATED v3: added bucket columns from reference code
# The price_simulator only uses the first 6 columns for simulation rows,
# but the full Gold table includes bucket enrichments from reference.
# Column selector is driven by YAML — the default here matches the
# updated pricing_job.yaml column_selector.columns config.
_DEFAULT_COLUMNS = [
    # Core pricing features (used by price_simulator)
    "sku_id",
    "price",
    "competitor_price",
    "inventory_level",
    "price_diff_pct",
    "demand_qty",
    # Bucket enrichments (from reference code — new in v3)
    "inventory_bucket",
    "demand_bucket",
    "competitor_bucket",
    "competitor_name",
    "all_competitors_json",
]


# ─────────────────────────────────────────────────────────────────────────────
@FeatureRegistry.register("column_renamer")
class ColumnRenamer(FeatureBaseStage):
    """
    Renames columns in the DataFrame according to YAML config.

    Supports two YAML formats:
      Format A — dict:
        rename_map:
          list_price: price

      Format B — list (what pricing_job.yaml uses):
        renames:
          - old: list_price
            new: price

    Behaviour:
      - If the source column doesn't exist → skip with warning
      - If the target already exists → DROP it first, then rename
        (prevents AMBIGUOUS_REFERENCE when list_price → price while
         products.price already exists)
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Try both YAML param formats + hardcoded fallback ──────────────
        rename_map = self.get_param("rename_map")   # dict format
        renames    = self.get_param("renames")       # list format

        mapping = {}

        if rename_map and isinstance(rename_map, dict):
            mapping = rename_map

        elif renames and isinstance(renames, list):
            for entry in renames:
                if isinstance(entry, dict):
                    old = entry.get("old") or entry.get("source") or entry.get("from")
                    new = entry.get("new") or entry.get("target") or entry.get("to")
                    if old and new:
                        mapping[old] = new

        if not mapping:
            self.log_info(
                "[ColumnRenamer] No params from executor — using hardcoded defaults"
            )
            for entry in _DEFAULT_RENAMES:
                mapping[entry["old"]] = entry["new"]

        if not mapping:
            self.log_warning("[ColumnRenamer] Empty rename_map — no-op.")
            return df

        self.log_info(f"[ColumnRenamer] Applying {len(mapping)} renames ...")

        for old_name, new_name in mapping.items():

            if old_name not in df.columns:
                self.log_warning(f"  '{old_name}' not in df — skipping rename.")
                continue

            if old_name == new_name:
                continue

            if new_name in df.columns:
                self.log_info(
                    f"  Target '{new_name}' already exists — "
                    f"dropping before renaming '{old_name}' → '{new_name}'"
                )
                df = df.drop(new_name)

            df = df.withColumnRenamed(old_name, new_name)
            self.log_info(f"  ✅ '{old_name}' → '{new_name}'")

        # ── Deduplicate any remaining duplicate column names ───────────────
        col_counts = {}
        for c in df.columns:
            col_counts[c] = col_counts.get(c, 0) + 1

        duplicates = [c for c, n in col_counts.items() if n > 1]
        if duplicates:
            self.log_warning(
                f"  Duplicate columns after rename: {duplicates} — deduplicating."
            )
            seen = set()
            keep = []
            for c in df.columns:
                if c not in seen:
                    keep.append(c)
                    seen.add(c)
            df = df.select(keep)

        return df


# ─────────────────────────────────────────────────────────────────────────────
@FeatureRegistry.register("column_selector")
class ColumnSelector(FeatureBaseStage):
    """
    Selects final list of columns from the DataFrame.

    Columns that don't exist are skipped with a warning (no crash).
    The default columns now include bucket enrichments from reference code.

    YAML params:
      columns:
        - sku_id
        - price
        - competitor_price
        - inventory_level
        - price_diff_pct
        - demand_qty
        - inventory_bucket
        - demand_bucket
        - competitor_bucket
        - competitor_name
        - all_competitors_json
    """

    def process(self, df: DataFrame) -> DataFrame:

        columns = self.get_param("columns")

        if not columns:
            self.log_info(
                "[ColumnSelector] No params from executor — using hardcoded defaults"
            )
            columns = _DEFAULT_COLUMNS

        if not columns:
            self.log_warning("[ColumnSelector] No columns specified — no-op.")
            return df

        # ── Deduplicate df columns first ──────────────────────────────────
        col_counts = {}
        for c in df.columns:
            col_counts[c] = col_counts.get(c, 0) + 1

        ambiguous = [c for c in df.columns if col_counts.get(c, 0) > 1]
        if ambiguous:
            self.log_warning(
                f"  Ambiguous columns detected: {list(set(ambiguous))} — deduplicating."
            )
            seen = set()
            keep = []
            for c in df.columns:
                if c not in seen:
                    keep.append(c)
                    seen.add(c)
            df = df.select(keep)

        # ── Select only columns that exist ────────────────────────────────
        existing = [c for c in columns if c     in df.columns]
        missing  = [c for c in columns if c not in df.columns]

        if missing:
            self.log_warning(
                f"  Columns not in df (skipped): {missing}"
            )

        if not existing:
            self.log_warning(
                "  None of the requested columns exist — no-op."
            )
            return df

        self.log_info(
            f"[ColumnSelector] Selecting {len(existing)}/{len(columns)} "
            f"columns: {existing}"
        )

        return df.select(existing)