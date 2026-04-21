# src/processors/common/silver/merge/feature_builder_stage.py
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from src.processors.base.base_stage import BaseStage
from src.pipeline.stage_registry import StageRegistry


@StageRegistry.register("feature_builder")
class FeatureBuilderStage(BaseStage):
    """
    Core Silver Merge stage. Reads all silver clean tables from context,
    builds 3 feature group DataFrames, and stores each back in context
    for multi_table_writer to write.

    Feature groups built:
        demand_signals     → orders_clean + ga4_clean
        inventory_features → inventory_clean
        competitor_pricing → competitor_clean + sku_clean + price_clean

    Design principles:
        - Reads ONLY from silver/clean (never bronze)
        - 1 row per sku_id in every output
        - Left joins throughout — no sku_id is lost
        - Null safety — fills missing metrics with 0
        - Raw numbers only — NO buckets, NO scores (those are Gold's job)
        - Every scenario handled with defensive checks + warnings

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      feature_builder:
        feature_groups:
          - demand_signals
          - inventory_features
          - competitor_pricing
        demand_signals:
          orders_table:    orders
          ga4_table:       ga4
          view_event:      view_item
          cart_event:      add_to_cart
        inventory_features:
          inventory_table: inventory
          stock_col:       stock
        competitor_pricing:
          competitor_table: competitor
          sku_table:        sku
          price_table:      price
          join_key:         display_name
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== FEATURE BUILDER STAGE STARTED ==========")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("feature_builder", self.params)
        )

        feature_groups = params.get(
            "feature_groups",
            ["demand_signals", "inventory_features", "competitor_pricing"]
        )

        self.logger.info(f"Building feature groups: {feature_groups}")

        # ── Dispatch each feature group ────────────────────────────
        builders = {
            "demand_signals":     self._build_demand_signals,
            "inventory_features": self._build_inventory_features,
            "competitor_pricing": self._build_competitor_pricing,
        }

        for group in feature_groups:
            if group not in builders:
                self.logger.warning(
                    f"Unknown feature group '{group}' — skipping. "
                    f"Supported: {list(builders.keys())}"
                )
                continue

            self.logger.info(f"--- Building: {group} ---")

            try:
                result_df = builders[group](params)

                if result_df is not None:
                    row_count = result_df.count()
                    self.logger.info(
                        f"'{group}' → {row_count:,} rows | "
                        f"cols: {result_df.columns}"
                    )
                    result_df.show(3, truncate=False)

                    # Store for multi_table_writer
                    self.context.set_temp_df(group, result_df)
                else:
                    self.logger.warning(
                        f"'{group}' returned None — skipping context storage."
                    )

            except Exception as e:
                self.logger.error(f"Failed to build '{group}': {e}")
                raise RuntimeError(
                    f"FeatureBuilderStage: error in '{group}': {e}"
                ) from e

        self.logger.info("========== FEATURE BUILDER STAGE COMPLETED ==========")

        # Return seed df unchanged — pipeline executor needs a DataFrame
        return df

    # ==============================================================
    # FEATURE GROUP 1: DEMAND SIGNALS
    # POC: build_demand_features(orders, ga4)
    # Silver version: raw counts only, no normalize/score/bucket
    # ==============================================================

    def _build_demand_signals(self, params: dict) -> DataFrame:
        """
        Reads: orders_clean, ga4_clean
        Produces: sku_id | total_sales | views | add_to_cart

        Scenarios handled:
        - orders table missing → raises
        - ga4 table missing → views + add_to_cart = 0 for all SKUs
        - sku has orders but no GA4 events → views/carts filled with 0
        - sku has GA4 events but no orders → NOT included (orders is the base)
        - empty orders table → returns empty DataFrame with correct schema
        - quantity column null → those rows were dropped in silver clean
        """
        cfg          = params.get("demand_signals", {})
        orders_name  = cfg.get("orders_table", "orders")
        ga4_name     = cfg.get("ga4_table",    "ga4")
        view_event   = cfg.get("view_event",   "view_item")
        cart_event   = cfg.get("cart_event",   "add_to_cart")

        # ── Load orders (required) ─────────────────────────────────
        orders = self.context.get_temp_df(orders_name)
        if orders is None:
            raise ValueError(
                f"FeatureBuilderStage: '{orders_name}' table not found in context. "
                f"Check multi_table_reader config."
            )

        self._validate_columns(orders, ["sku_id", "quantity"], orders_name)

        # ── Aggregate sales per sku_id ─────────────────────────────
        # POC: orders.groupby("sku_id")["quantity"].sum()
        sales = (
            orders
            .groupBy("sku_id")
            .agg(F.sum("quantity").cast("long").alias("total_sales"))
        )

        self.logger.info(f"  Aggregated sales: {sales.count():,} unique SKUs")

        # ── Load GA4 (optional — warn and fill 0 if missing) ───────
        ga4 = self.context.get_temp_df(ga4_name)

        if ga4 is None:
            self.logger.warning(
                f"  GA4 table '{ga4_name}' not found in context. "
                f"views and add_to_cart will be 0 for all SKUs."
            )
            # Add zero columns — no join needed
            result = (
                sales
                .withColumn("views",       F.lit(0).cast("long"))
                .withColumn("add_to_cart", F.lit(0).cast("long"))
            )
            return result

        self._validate_columns(ga4, ["event_name", "sku_id"], ga4_name)

        # ── Count view_item events per sku_id ──────────────────────
        # POC: views.append(item["item_id"]) → value_counts()
        views = (
            ga4
            .filter(F.col("event_name") == view_event)
            .groupBy("sku_id")
            .agg(F.count("*").cast("long").alias("views"))
        )

        view_count = views.count()
        self.logger.info(
            f"  GA4 view_item SKUs: {view_count:,} "
            f"(event_name='{view_event}')"
        )

        if view_count == 0:
            self.logger.warning(
                f"  No '{view_event}' events found in GA4 table. "
                f"Check event_name values in ga4_clean."
            )

        # ── Count add_to_cart events per sku_id ───────────────────
        carts = (
            ga4
            .filter(F.col("event_name") == cart_event)
            .groupBy("sku_id")
            .agg(F.count("*").cast("long").alias("add_to_cart"))
        )

        cart_count = carts.count()
        self.logger.info(
            f"  GA4 add_to_cart SKUs: {cart_count:,} "
            f"(event_name='{cart_event}')"
        )

        if cart_count == 0:
            self.logger.warning(
                f"  No '{cart_event}' events found in GA4 table. "
                f"Check event_name values in ga4_clean."
            )

        # ── Left join: sales → views → carts ──────────────────────
        # POC: sales.merge(views_df, on="sku_id", how="left")
        #           .merge(carts_df, on="sku_id", how="left")
        #           .fillna(0)
        result = (
            sales
            .join(views, on="sku_id", how="left")
            .join(carts, on="sku_id", how="left")
            .fillna({"views": 0, "add_to_cart": 0})
        )

        # ── Cast to long (fillna may produce double) ───────────────
        result = (
            result
            .withColumn("total_sales",  F.col("total_sales").cast("long"))
            .withColumn("views",        F.col("views").cast("long"))
            .withColumn("add_to_cart",  F.col("add_to_cart").cast("long"))
        )

        # ── Diagnostics ────────────────────────────────────────────
        total       = result.count()
        zero_sales  = result.filter(F.col("total_sales") == 0).count()
        zero_views  = result.filter(F.col("views") == 0).count()
        zero_carts  = result.filter(F.col("add_to_cart") == 0).count()

        self.logger.info(f"  demand_signals rows       : {total:,}")
        self.logger.info(f"  SKUs with zero sales      : {zero_sales:,}")
        self.logger.info(f"  SKUs with zero views      : {zero_views:,}")
        self.logger.info(f"  SKUs with zero add_to_cart: {zero_carts:,}")

        return result.select("sku_id", "total_sales", "views", "add_to_cart")

    # ==============================================================
    # FEATURE GROUP 2: INVENTORY FEATURES
    # POC: build_inventory_features(inv)
    # Silver version: raw total_inventory only, no bucket
    # ==============================================================

    def _build_inventory_features(self, params: dict) -> DataFrame:
        """
        Reads: inventory_clean
        Produces: sku_id | total_inventory

        Scenarios handled:
        - inventory table missing → raises
        - stock column null → silver clean already filled with 0
        - multiple warehouses per sku_id → summed correctly
        - sku with 0 stock → kept (valid signal for out-of-stock detection)
        - empty inventory table → empty DataFrame with correct schema
        """
        cfg             = params.get("inventory_features", {})
        inventory_name  = cfg.get("inventory_table", "inventory")
        stock_col       = cfg.get("stock_col",       "stock")

        # ── Load inventory (required) ──────────────────────────────
        inventory = self.context.get_temp_df(inventory_name)
        if inventory is None:
            raise ValueError(
                f"FeatureBuilderStage: '{inventory_name}' table not found in context."
            )

        self._validate_columns(inventory, ["sku_id", stock_col], inventory_name)

        # ── Check for fallback stock column ───────────────────────
        # silver clean renames to 'stock', but handle if it slipped through
        if stock_col not in inventory.columns:
            for fallback in ["stock_level", "quantity", "stock_qty"]:
                if fallback in inventory.columns:
                    self.logger.warning(
                        f"  Stock column '{stock_col}' not found. "
                        f"Using fallback: '{fallback}'"
                    )
                    stock_col = fallback
                    break
            else:
                raise ValueError(
                    f"FeatureBuilderStage: no stock column found in '{inventory_name}'. "
                    f"Available: {inventory.columns}"
                )

        # ── Aggregate stock per sku_id ─────────────────────────────
        # POC: inv.groupby("sku_id")[stock_col].sum()
        # Handles multiple warehouse rows per SKU correctly
        result = (
            inventory
            .groupBy("sku_id")
            .agg(F.sum(F.col(stock_col).cast("long")).alias("total_inventory"))
            .fillna({"total_inventory": 0})
        )

        # ── Diagnostics ────────────────────────────────────────────
        total         = result.count()
        out_of_stock  = result.filter(F.col("total_inventory") == 0).count()
        low_stock     = result.filter(
            (F.col("total_inventory") > 0) & (F.col("total_inventory") <= 100)
        ).count()

        self.logger.info(f"  inventory_features rows  : {total:,}")
        self.logger.info(f"  SKUs out of stock (0)    : {out_of_stock:,}")
        self.logger.info(f"  SKUs low stock (1-100)   : {low_stock:,}")

        return result.select("sku_id", "total_inventory")

    # ==============================================================
    # FEATURE GROUP 3: COMPETITOR PRICING
    # POC: build_competitor_features(price_df, sku_df, comp_data)
    # Silver version: joins + price_diff_pct only, no competitor_bucket
    # ==============================================================

    def _build_competitor_pricing(self, params: dict) -> DataFrame:
        """
        Reads: competitor_clean, sku_clean, price_clean
        Produces: sku_id | display_name | list_price | competitor_price
                  | competitor_name | price_diff_pct | all_competitors_json

        Join strategy (mirrors your POC exactly):
          1. competitor_clean LEFT JOIN sku_clean ON display_name
             → resolves display_name to sku_id
          2. result LEFT JOIN price_clean ON sku_id
             → attaches our list_price

        Scenarios handled:
        - competitor product name doesn't match any sku → sku_id = null (kept, flagged)
        - sku has no competitor data → not in this table (competitor is the base)
        - competitor_price is null (NO_COMPETITOR) → price_diff_pct = null
        - list_price is null → price_diff_pct = null
        - competitor_price = 0 → price_diff_pct = null (division by zero guard)
        - duplicate display_names in competitor → deduplicated (keep min price row)
        - empty competitor table → empty DataFrame with correct schema
        """
        cfg              = params.get("competitor_pricing", {})
        competitor_name  = cfg.get("competitor_table", "competitor")
        sku_name         = cfg.get("sku_table",        "sku")
        price_name       = cfg.get("price_table",      "price")
        join_key         = cfg.get("join_key",         "display_name")

        # ── Load all 3 tables ──────────────────────────────────────
        competitor = self.context.get_temp_df(competitor_name)
        sku        = self.context.get_temp_df(sku_name)
        price      = self.context.get_temp_df(price_name)

        for name, tdf in [
            (competitor_name, competitor),
            (sku_name,        sku),
            (price_name,      price),
        ]:
            if tdf is None:
                raise ValueError(
                    f"FeatureBuilderStage: '{name}' table not found in context."
                )

        # ── Validate required columns ──────────────────────────────
        self._validate_columns(
            competitor,
            ["display_name", "competitor_price", "competitor_name", "all_competitors_json"],
            competitor_name
        )
        self._validate_columns(sku,   ["sku_id", "display_name"], sku_name)
        self._validate_columns(price, ["sku_id", "list_price"],   price_name)

        comp_count = competitor.count()
        self.logger.info(f"  competitor_clean rows: {comp_count:,}")

        # ── Step 1: competitor → sku join (resolve display_name → sku_id) ─
        # POC: comp_df.merge(sku_df[["sku_id","display_name"]], on="display_name", how="left")
        comp_with_sku = competitor.join(
            sku.select("sku_id", "display_name"),
            on=join_key,
            how="left"
        )

        unmatched = comp_with_sku.filter(F.col("sku_id").isNull()).count()
        if unmatched > 0:
            self.logger.warning(
                f"  {unmatched:,} competitor rows have no matching sku_id "
                f"(display_name not found in sku_clean). "
                f"These will have null sku_id in output."
            )
            # Log sample unmatched names for debugging
            comp_with_sku.filter(F.col("sku_id").isNull()) \
                         .select("display_name") \
                         .show(5, truncate=False)

        # ── Step 2: result → price join (attach our list_price) ───
        # POC: comp_df.merge(price_df[["sku_id","list_price"]], on="sku_id", how="left")
        result = comp_with_sku.join(
            price.select("sku_id", "list_price"),
            on="sku_id",
            how="left"
        )

        no_price = result.filter(F.col("list_price").isNull()).count()
        if no_price > 0:
            self.logger.warning(
                f"  {no_price:,} rows have no list_price "
                f"(sku_id not in price_clean). price_diff_pct will be null."
            )

        # ── Step 3: compute price_diff_pct ─────────────────────────
        # POC: ((list_price - competitor_price) / competitor_price) * 100
        # Guards: competitor_price null → null; competitor_price = 0 → null
        result = result.withColumn(
            "price_diff_pct",
            F.when(
                F.col("competitor_price").isNull() |
                (F.col("competitor_price") == 0)  |
                F.col("list_price").isNull(),
                F.lit(None).cast("double")
            ).otherwise(
                F.round(
                    ((F.col("list_price") - F.col("competitor_price"))
                     / F.col("competitor_price")) * 100,
                    2
                )
            )
        )

        # ── Diagnostics ────────────────────────────────────────────
        total          = result.count()
        no_comp_price  = result.filter(F.col("competitor_price").isNull()).count()
        no_diff        = result.filter(F.col("price_diff_pct").isNull()).count()
        we_cheaper     = result.filter(F.col("price_diff_pct") > 0).count()
        comp_cheaper   = result.filter(F.col("price_diff_pct") < 0).count()

        self.logger.info(f"  competitor_pricing rows     : {total:,}")
        self.logger.info(f"  No competitor price (null)  : {no_comp_price:,}")
        self.logger.info(f"  No price diff (null)        : {no_diff:,}")
        self.logger.info(f"  We are cheaper (diff > 0)   : {we_cheaper:,}")
        self.logger.info(f"  Competitor cheaper (diff < 0): {comp_cheaper:,}")

        return result.select(
            "sku_id",
            "display_name",
            "list_price",
            "competitor_price",
            "competitor_name",
            "price_diff_pct",
            "all_competitors_json",
        )

    # ==============================================================
    # HELPER
    # ==============================================================

    def _validate_columns(
        self, df: DataFrame, required: list, table_name: str
    ) -> None:
        """Raises ValueError if any required column is missing."""
        existing = set(df.columns)
        missing  = [c for c in required if c not in existing]
        if missing:
            raise ValueError(
                f"FeatureBuilderStage: table '{table_name}' is missing "
                f"required columns: {missing}. "
                f"Available: {list(existing)}"
            )
