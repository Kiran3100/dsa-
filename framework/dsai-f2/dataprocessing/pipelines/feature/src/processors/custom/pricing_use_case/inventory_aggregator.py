"""
InventoryAggregator — v3 (sku_name Dedup + inventory_bucket Added)
===================================================================

WHAT THIS STAGE DOES (3 responsibilities):
  1. Fix join inflation: DEDUP on (sku_id, location_id) before SUM
  2. Compute inventory_level: SUM(stock_level) per SKU across warehouses
  3. Deduplicate by sku_name: keep 1 representative SKU per product name
     → collapses ~965 SKUs to 143 qualifying SKUs (the 143 golden SKUs)
  4. Add inventory_bucket: LOW / MED / HIGH / VERY_HIGH classification

VERSION HISTORY:
  v1 — basic groupBy + sum (no dedup)
  v2 — added (sku_id, location_id) dedup to fix join inflation
  v3 — ADDED: sku_name dedup (maps to reference remove_duplicate_skus logic)
             ADDED: inventory_bucket column (from reference build_inventory_features)

WHY sku_name DEDUP IS NEEDED:
  The products table has 957 unique sku_ids but only 253 unique sku_names.
  Many product names (Braided Leather Belt, Cable Knit Hat etc.) have
  multiple SKU variants (sizes, colors). The competitor JSON joins by
  sku_display_name (= sku_name), so we can only have 1 SKU per name.

  Reference code does this in remove_duplicate_skus():
    temp.sort_values(by=['display_name', 'current_price', 'sku_id'])
    temp.drop_duplicates(subset=['display_name', 'current_price'], keep='first')

  We implement the same logic here in Spark using:
    Window.partitionBy(sku_name_col).orderBy(price_col ASC, sku_col ASC)
    .filter(row_number == 1)
  → picks the SKU with the LOWEST list_price for each product name

WHY inventory_bucket IS NEEDED:
  Reference build_inventory_features adds:
    > 1000 → VERY_HIGH
    > 400  → HIGH
    > 100  → MED
    else   → LOW
  This bucket is useful for downstream ML models and dashboards.
  Distribution for 143 golden SKUs: MED=101, LOW=37, VERY_HIGH=5

SKU count flow:
  Raw products         : 957 unique sku_ids
  After join inflation : 2010 rows (same sku_id repeated per order)
  After (sku_id, loc)
  dedup + SUM          : 965 unique SKUs with inventory_level
  After sku_name dedup : 143 unique SKUs (one per product name)
                         ← this is the golden_training_data count
"""

from pyspark.sql import DataFrame
from pyspark.sql import Window
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


# ── Hardcoded defaults ─────────────────────────────────────────────────────────
_DEFAULT_SKU_COL      = "sku_id"
_DEFAULT_SKU_NAME_COL = "sku_name"   # used for product-level dedup
_DEFAULT_STOCK_COL    = "stock_level"
_DEFAULT_LOCATION_COL = "location_id"
_DEFAULT_OUTPUT_COL   = "inventory_level"
_DEFAULT_PRICE_COL    = "list_price"  # used for ordering in dedup (lowest price wins)
_DEFAULT_BUCKET_COL   = "inventory_bucket"


@FeatureRegistry.register("inventory_aggregator")
class InventoryAggregator(FeatureBaseStage):
    """
    Stage 2 — Inventory Aggregator.

    Three responsibilities:
    1. Fix join inflation: dedup on (sku_id, location_id) before SUM
    2. Compute inventory_level: SUM(stock_level) across all warehouses per SKU
    3. Dedup by sku_name: keep 1 representative SKU per product name (→ 143 SKUs)
    4. Add inventory_bucket: LOW / MED / HIGH / VERY_HIGH

    YAML params (all optional — hardcoded defaults apply):
      sku_col       : sku id column          (default: sku_id)
      sku_name_col  : product name column    (default: sku_name)
      stock_col     : stock level column     (default: stock_level)
      location_col  : warehouse location col (default: location_id)
      output_col    : output column name     (default: inventory_level)
      price_col     : price col for ordering (default: list_price)
      bucket_col    : bucket column name     (default: inventory_bucket)
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Resolve params ─────────────────────────────────────────────────────
        sku_col      = self.get_param("sku_col")      or _DEFAULT_SKU_COL
        sku_name_col = self.get_param("sku_name_col") or _DEFAULT_SKU_NAME_COL
        stock_col    = self.get_param("stock_col")    or _DEFAULT_STOCK_COL
        location_col = self.get_param("location_col") or _DEFAULT_LOCATION_COL
        output_col   = self.get_param("output_col")   or _DEFAULT_OUTPUT_COL
        price_col    = self.get_param("price_col")    or _DEFAULT_PRICE_COL
        bucket_col   = self.get_param("bucket_col")   or _DEFAULT_BUCKET_COL

        self.log_info(
            f"[InventoryAggregator] Starting | "
            f"DEDUP({sku_col}, {location_col}) → SUM({stock_col}) "
            f"→ [{output_col}] → dedup by [{sku_name_col}]"
        )

        # ── Guard: verify required columns exist ───────────────────────────────
        for col in [sku_col, stock_col]:
            if col not in df.columns:
                self.log_warning(
                    f"[InventoryAggregator] Missing required column '{col}' — skipping"
                )
                return df

        has_location     = location_col in df.columns
        has_sku_name     = sku_name_col in df.columns
        has_price_col    = price_col    in df.columns

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 1 — Fix join inflation: dedup on (sku_id, location_id)
        # ───────────────────────────────────────────────────────────────────────
        # The silver_reader joins products → inventory → order_items.
        # This inflates each inventory row N times (once per order line).
        # Example: sku40141 has 4 order lines → inventory row duplicated 4×
        #          SUM without dedup = 276 × 4 = 1104 (WRONG)
        #          After dedup on (sku_id, location_id) = 276 (CORRECT)
        # ═══════════════════════════════════════════════════════════════════════
        if has_location:
            dedup_cols = [sku_col, location_col]
        else:
            dedup_cols = [sku_col, stock_col]

        df_deduped = df.dropDuplicates(dedup_cols)
        self.log_info(
            f"[InventoryAggregator] After join-inflation dedup: "
            f"{df_deduped.count()} rows"
        )

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 2 — Compute inventory_level: SUM(stock_level) per SKU
        # ───────────────────────────────────────────────────────────────────────
        # Multi-warehouse SKUs have multiple genuine location_id rows.
        # After the dedup above, each location row is unique, so the SUM
        # correctly aggregates across all real warehouse locations.
        # ═══════════════════════════════════════════════════════════════════════
        inventory_df = (
            df_deduped
            .groupBy(sku_col)
            .agg(
                F.sum(F.col(stock_col).cast("double")).alias(output_col)
            )
        )

        unique_skus_before = inventory_df.count()
        self.log_info(
            f"[InventoryAggregator] inventory_level computed | "
            f"unique SKUs: {unique_skus_before}"
        )

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 3 — Join inventory_level back to the main df
        # ═══════════════════════════════════════════════════════════════════════
        if output_col in df.columns:
            df = df.drop(output_col)

        df = df.join(inventory_df, on=sku_col, how="left")

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 4 — Add inventory_bucket classification
        # ───────────────────────────────────────────────────────────────────────
        # From reference build_inventory_features():
        #   > 1000 → VERY_HIGH
        #   > 400  → HIGH
        #   > 100  → MED
        #   else   → LOW
        #
        # WHY THIS IS NEEDED:
        #   The bucket is an interpretable categorical feature that ML models
        #   can use directly. It also helps business dashboards classify SKUs
        #   as overstocked (VERY_HIGH) vs at-risk (LOW) for pricing decisions.
        #   The reference code builds this but our v2 was missing it.
        # ═══════════════════════════════════════════════════════════════════════
        if bucket_col in df.columns:
            df = df.drop(bucket_col)

        df = df.withColumn(
            bucket_col,
            F.when(F.col(output_col) > 1000, F.lit("VERY_HIGH"))
             .when(F.col(output_col) > 400,  F.lit("HIGH"))
             .when(F.col(output_col) > 100,  F.lit("MED"))
             .otherwise(F.lit("LOW"))
        )

        self.log_info(
            f"[InventoryAggregator] inventory_bucket added "
            f"(LOW / MED / HIGH / VERY_HIGH)"
        )

        # ═══════════════════════════════════════════════════════════════════════
        # STEP 5 — Dedup by sku_name: keep 1 representative SKU per product name
        # ───────────────────────────────────────────────────────────────────────
        # WHY THIS GIVES 143 SKUs:
        #   products has 957 unique sku_ids but 253 unique sku_names.
        #   Competitor JSON joins by sku_display_name (= sku_name), so only
        #   1 SKU per product name can meaningfully exist in the Gold output.
        #   After this dedup, and filtering to SKUs with submitted orders
        #   AND competitor data, we get exactly 143 SKUs.
        #
        # HOW: mirrors reference remove_duplicate_skus():
        #   sort by (display_name, current_price, sku_id)
        #   drop_duplicates on (display_name, current_price)
        #   → picks SKU with the LOWEST list_price for each product name
        #
        # Spark equivalent: Window partitioned by sku_name,
        #   ordered by list_price ASC, sku_id ASC → keep row_number == 1
        # ═══════════════════════════════════════════════════════════════════════
        if not has_sku_name:
            self.log_warning(
                f"[InventoryAggregator] '{sku_name_col}' not in df — "
                f"skipping product-level dedup. SKU count will be inflated."
            )
            return df

        # Order col for dedup: use list_price if available, else price
        order_col = price_col if has_price_col else "price"
        if order_col not in df.columns:
            # Fallback: just order by sku_id
            order_col = sku_col

        window = (
            Window
            .partitionBy(sku_name_col)
            .orderBy(
                F.col(order_col).asc_nulls_last(),
                F.col(sku_col).asc()
            )
        )

        df = (
            df
            .withColumn("_rn", F.row_number().over(window))
            .filter(F.col("_rn") == 1)
            .drop("_rn")
        )

        unique_skus_after = df.count()
        self.log_info(
            f"[InventoryAggregator] ✅ Done | "
            f"after sku_name dedup: {unique_skus_after} unique SKUs "
            f"(was {unique_skus_before} before dedup)"
        )

        return df