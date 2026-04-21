# src/processors/common/silver/transform/select_columns_stage.py
from pyspark.sql import DataFrame

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("select_columns")
class SelectColumnsStage(BaseStage):
    """
    Keeps only the columns listed in config. Drops everything else.

    Replaces your POC's:
        return df[["sku_id", "list_price"]]
        return df[["sku_id", "stock"]]
        return df[["sku_id", "quantity"]]

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      select_columns:
        columns: [sku_id, list_price]
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== SELECT COLUMNS STAGE STARTED ==========")

        if df is None:
            self.logger.error("Received None DataFrame. Skipping stage.")
            return None

        self.logger.info(f"Incoming columns ({len(df.columns)}): {df.columns}")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("select_columns", self.params)
        )

        columns_to_keep = params.get("columns", [])

        if not columns_to_keep:
            self.logger.warning(
                "No columns configured in select_columns. "
                "Stage is a no-op — all columns retained."
            )
            return df

        # ── Validate all requested columns exist ──────────────────
        existing = set(df.columns)
        missing  = [c for c in columns_to_keep if c not in existing]

        if missing:
            raise ValueError(
                f"SelectColumnsStage: requested column(s) not found: {missing}. "
                f"Available columns: {list(existing)}"
            )

        result_df = df.select(*columns_to_keep)

        dropped = set(df.columns) - set(columns_to_keep)
        self.logger.info(
            f"Kept   {len(columns_to_keep)} column(s): {columns_to_keep}"
        )
        self.logger.info(
            f"Dropped {len(dropped)} column(s): {sorted(dropped)}"
        )

        self.logger.info("========== SELECT COLUMNS STAGE COMPLETED ==========")

        return result_df