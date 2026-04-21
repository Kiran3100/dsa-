# src/processors/common/silver/transform/rename_columns_stage.py
from pyspark.sql import DataFrame

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("rename_columns")
class RenameColumnsStage(BaseStage):
    """
    Renames columns using a fixed mapping declared in config.
    Raises if a source column doesn't exist.

    Different from column_alias_resolver:
      - This does direct renames with no fallback logic
      - Use for guaranteed renames like catalog_ref_id → sku_id

    Replaces your POC's:
        df = df.rename(columns={"catalog_ref_id": "sku_id"})

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      rename_columns:
        catalog_ref_id: sku_id      # old_name: new_name
        order_qty: quantity
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== RENAME COLUMNS STAGE STARTED ==========")

        if df is None:
            self.logger.error("Received None DataFrame. Skipping stage.")
            return None

        self.logger.info(f"Incoming columns: {df.columns}")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("rename_columns", self.params)
        )

        if not params:
            self.logger.warning(
                "No rename mappings configured in rename_columns. "
                "Stage is a no-op."
            )
            return df

        self.logger.info(f"Rename mappings: {params}")

        result_df = df
        existing  = set(df.columns)

        for old_name, new_name in params.items():
            # ── Validate source column exists ──────────────────────
            if old_name not in existing:
                raise ValueError(
                    f"RenameColumnsStage: source column '{old_name}' not found. "
                    f"Available columns: {list(existing)}"
                )

            result_df = result_df.withColumnRenamed(old_name, new_name)
            existing  = set(result_df.columns)

            self.logger.info(f"  Renamed: '{old_name}' → '{new_name}'")

        self.logger.info(f"Output columns: {result_df.columns}")
        self.logger.info("========== RENAME COLUMNS STAGE COMPLETED ==========")

        return result_df