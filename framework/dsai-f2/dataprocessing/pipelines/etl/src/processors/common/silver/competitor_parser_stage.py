# src/processors/common/silver/transform/competitor_parser_stage.py
import json

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType
)

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("competitor_parser")
class CompetitorParserStage(BaseStage):
    """
    Handles full competitor JSON transformation in ONE stage.

    Confirmed bronze schema (from read_bronze output):
    ---------------------------------------------------
    After exploding results[], each product row has:

        name      : string
        summary   : struct
            amazon.com  : struct<price:string, stock:boolean, total_price:string>
            bestbuy.com : struct<price:string, stock:boolean, total_price:string>
            ebay.com    : struct<price:string, stock:boolean, total_price:string>
            target.com  : struct<price:string, stock:boolean, total_price:string>
            walmart.com : struct<price:string, stock:boolean, total_price:string>

    NOTE: price is string in bronze (Spark JSON reader kept it as-is).
    This stage casts each site price string → double during extraction.

    Stage Steps:
    1. Explode results[] → one row per product
    2. Extract name from struct
    3. Extract price per site using backtick-escaped col path,
       cast string → double directly in the column expression
    4. UDF finds min price + site, builds all_competitors_json
    5. Output: display_name, competitor_price, competitor_name,
               all_competitors_json

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      competitor_parser:
        results_col: results
        name_col: name
        summary_col: summary
        sites:
          - amazon.com
          - bestbuy.com
          - ebay.com
          - target.com
          - walmart.com
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== COMPETITOR PARSER STAGE STARTED ==========")

        if df is None:
            self.logger.error("Received None DataFrame. Skipping stage.")
            return None

        self.logger.info(f"Incoming columns   : {df.columns}")
        self.logger.info(f"Incoming row count : {df.count():,}")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("competitor_parser", self.params)
        )

        results_col = params.get("results_col", "results")
        name_col    = params.get("name_col",    "name")
        summary_col = params.get("summary_col", "summary")
        sites       = params.get("sites", [
            "amazon.com",
            "bestbuy.com",
            "ebay.com",
            "target.com",
            "walmart.com",
        ])

        # ── Step 1: Validate + explode results[] ───────────────────
        if results_col not in df.columns:
            raise ValueError(
                f"CompetitorParserStage: '{results_col}' column not found. "
                f"Available: {df.columns}"
            )

        self.logger.info(f"Exploding '{results_col}' → one row per product")

        df = df.select(F.explode(F.col(results_col)).alias("_item"))

        after_explode = df.count()
        self.logger.info(f"Rows after explode: {after_explode:,}")

        # ── Step 2: Extract name + price per site ──────────────────
        # price field is string in bronze → cast to double here
        # backtick escaping required for field names containing dots
        site_price_cols = []
        for site in sites:
            safe_alias = f"_price_{site.replace('.', '_')}"
            col_expr = (
                F.col(f"_item.{summary_col}.`{site}`.price")
                 .cast(DoubleType())          # string → double (nulls if unparseable)
                 .alias(safe_alias)
            )
            site_price_cols.append(col_expr)

        df = df.select(
            F.col(f"_item.{name_col}").alias("_name"),
            *site_price_cols,
        )

        self.logger.info(f"Schema after extraction: {df.schema.simpleString()}")

        # ── Step 3: Pure Native Spark SQL Transforms ───────────────
        # Avoiding Python UDFs completely bypasses the PySpark Windows 
        # RecursionError bug and executes 100x faster inside the Scala JVM.

        price_cols = [F.col(f"_price_{s.replace('.', '_')}") for s in sites]
        
        # 1. competitor_price = minimum of all site prices
        # F.least ignores nulls natively
        df = df.withColumn("competitor_price", F.least(*price_cols))

        # 2. competitor_name = site name matching the minimum price
        site_expr = None
        for site in sites:
            col_ref = F.col(f"_price_{site.replace('.', '_')}")
            if site_expr is None:
                site_expr = F.when(col_ref == F.col("competitor_price"), F.lit(site))
            else:
                site_expr = site_expr.when(col_ref == F.col("competitor_price"), F.lit(site))
        
        df = df.withColumn("competitor_name", site_expr)

        # 3. all_competitors_json
        struct_fields = []
        for site in sites:
            col_ref = F.col(f"_price_{site.replace('.', '_')}")
            # Rounding and casting directly in Spark
            struct_fields.append(
                F.round(col_ref, 2).cast(StringType()).alias(site)
            )
            
        # Create a struct and use to_json to gracefully stringify ignoring nulls
        df = df.withColumn(
            "all_competitors_json",
            F.to_json(F.struct(*struct_fields), {"ignoreNullFields": "true"})
        )

        # ── Step 4: Final flat output ──────────────────────────────
        result_df = df.select(
            F.col("_name").alias("display_name"),
            F.col("competitor_price"),
            F.col("competitor_name"),
            F.col("all_competitors_json"),
        )

        # ── Log results ────────────────────────────────────────────
        row_count = result_df.count()
        no_comp   = result_df.filter(F.col("competitor_price").isNull()).count()

        self.logger.info(f"Products parsed             : {row_count:,}")
        self.logger.info(f"With competitor price       : {row_count - no_comp:,}")
        self.logger.info(f"No competitor price (null)  : {no_comp:,}")
        self.logger.info(f"Output schema: {result_df.schema.simpleString()}")
        result_df.show(5, truncate=False)

        self.logger.info("========== COMPETITOR PARSER STAGE COMPLETED ==========")

        return result_df