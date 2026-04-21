# src/processors/common/silver/transform/explode_array_stage.py
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("explode_array")
class ExplodeArrayStage(BaseStage):
    """
    Explodes a nested array column into one row per array element,
    then extracts specified fields from the exploded struct.

    Replaces your POC's GA4 for-loop:
        for e in ga4:
            for item in e["items"]:
                if e["event_name"] == "view_item":
                    views.append(item["item_id"])

    Spark equivalent:
        df.withColumn("item", F.explode("items"))
          .select("event_name", col("item.item_id").alias("sku_id"))

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      explode_array:
        array_col: items             # column containing the array
        explode_alias: item          # temp name for exploded struct
        extract_fields:
          event_name: event_name     # output_col: source_col (from parent row)
          sku_id: item.item_id       # output_col: exploded_alias.field_name
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== EXPLODE ARRAY STAGE STARTED ==========")

        if df is None:
            self.logger.error("Received None DataFrame. Skipping stage.")
            return None

        self.logger.info(f"Incoming schema: {df.schema.simpleString()}")
        self.logger.info(f"Row count before explode: {df.count():,}")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("explode_array", self.params)
        )

        array_col      = params.get("array_col")
        explode_alias  = params.get("explode_alias", "exploded_item")
        extract_fields = params.get("extract_fields", {})

        if not array_col:
            raise ValueError(
                "ExplodeArrayStage: 'array_col' is required in stage_params.explode_array"
            )

        if array_col not in df.columns:
            raise ValueError(
                f"ExplodeArrayStage: array column '{array_col}' not found. "
                f"Available: {df.columns}"
            )

        self.logger.info(f"Exploding column: '{array_col}' → alias '{explode_alias}'")

        # ── Step 1: Explode the array ──────────────────────────────
        exploded_df = df.withColumn(explode_alias, F.explode(F.col(array_col)))

        # ── Step 2: Build select expressions ──────────────────────
        # extract_fields maps output_col_name → source_path
        # source_path can be:
        #   "event_name"       → top-level column from parent row
        #   "item.item_id"     → nested field in exploded struct
        select_exprs = []

        for output_col, source_path in extract_fields.items():
            # Check if source refers to the exploded struct or parent col
            if "." in source_path:
                # e.g. "item.item_id" → F.col("item.item_id")
                select_exprs.append(
                    F.col(source_path).alias(output_col)
                )
            else:
                # e.g. "event_name" → top-level parent column
                select_exprs.append(
                    F.col(source_path).alias(output_col)
                )

        if not select_exprs:
            self.logger.warning(
                "No extract_fields configured — returning full exploded DataFrame."
            )
            result_df = exploded_df
        else:
            result_df = exploded_df.select(*select_exprs)

        row_count = result_df.count()
        self.logger.info(f"Row count after explode: {row_count:,}")
        self.logger.info(f"Output schema: {result_df.schema.simpleString()}")
        result_df.show(5, truncate=False)

        self.logger.info("========== EXPLODE ARRAY STAGE COMPLETED ==========")

        return result_df