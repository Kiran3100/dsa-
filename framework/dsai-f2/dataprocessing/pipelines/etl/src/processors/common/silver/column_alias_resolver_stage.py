# src/processors/common/silver/transform/column_alias_resolver_stage.py
from pyspark.sql import DataFrame

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("column_alias_resolver")
class ColumnAliasResolverStage(BaseStage):
    """
    Detects column name aliases and renames the first match to the
    canonical column name. Raises if no alias is found.

    Replaces your POC's:
        if "list_price" not in df.columns:
            for alt in ["price", "selling_price", "mrp"]:
                if alt in df.columns:
                    df = df.rename(columns={alt: "list_price"})
                    break
        if "list_price" not in df.columns:
            raise Exception("No price column found")

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      column_alias_resolver:
        list_price: [list_price, price, selling_price, mrp]
        quantity:   [quantity, qty]
        stock:      [stock_level, quantity]

    How it works:
      - For each canonical_name → [alias_list] mapping:
        - Tries each alias in order
        - First match found → renamed to canonical_name
        - If canonical_name already exists → no rename needed
        - If nothing found → raises ValueError
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== COLUMN ALIAS RESOLVER STAGE STARTED ==========")

        if df is None:
            self.logger.error("Received None DataFrame. Skipping stage.")
            return None

        self.logger.info(f"Incoming columns: {df.columns}")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("column_alias_resolver", self.params)
        )

        if not params:
            self.logger.warning(
                "No alias mappings configured in column_alias_resolver. "
                "Stage is a no-op."
            )
            return df

        self.logger.info(f"Alias mappings to resolve: {params}")

        result_df = df
        existing  = set(df.columns)

        for canonical_name, aliases in params.items():
            # ── Already has the canonical name — no rename needed ──
            if canonical_name in existing:
                self.logger.info(
                    f"  Column '{canonical_name}' already present — no rename needed."
                )
                continue

            # ── Try each alias in order ────────────────────────────
            matched = None
            for alias in aliases:
                if alias in existing:
                    matched = alias
                    break

            if matched is None:
                raise ValueError(
                    f"ColumnAliasResolverStage: could not find any alias for "
                    f"'{canonical_name}'. Tried: {aliases}. "
                    f"Available columns: {list(existing)}"
                )

            # ── Rename matched alias → canonical name ──────────────
            result_df = result_df.withColumnRenamed(matched, canonical_name)
            existing  = set(result_df.columns)

            self.logger.info(
                f"  Resolved: '{matched}' → '{canonical_name}'"
            )

        self.logger.info(f"Output columns: {result_df.columns}")
        self.logger.info("========== COLUMN ALIAS RESOLVER STAGE COMPLETED ==========")

        return result_df