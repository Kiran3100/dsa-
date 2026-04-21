# src/processors/common/silver/transform/column_validator_stage.py
from pyspark.sql import DataFrame

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("column_validator")
class ColumnValidatorStage(BaseStage):
    """
    Validates that all required columns are present in the DataFrame.
    Fails the pipeline immediately if any required column is missing.

    Replaces your POC's:
        for c in required:
            if c not in df.columns:
                raise Exception(f"{c} missing")

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      column_validator:
        required: [sku_id, display_name]
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== COLUMN VALIDATOR STAGE STARTED ==========")

        if df is None:
            self.logger.error("Received None DataFrame. Skipping stage.")
            return None

        self.logger.info(f"Incoming columns: {df.columns}")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("column_validator", self.params)
        )

        required_columns = params.get("required", [])

        if not required_columns:
            self.logger.warning(
                "No required columns configured in column_validator. "
                "Stage is a no-op."
            )
            return df

        self.logger.info(f"Validating required columns: {required_columns}")

        # ── Check which columns are missing ───────────────────────
        existing  = set(df.columns)
        missing   = [c for c in required_columns if c not in existing]

        if missing:
            raise ValueError(
                f"ColumnValidatorStage: required column(s) missing from DataFrame: "
                f"{missing}. Available columns: {list(existing)}"
            )

        self.logger.info(
            f"All {len(required_columns)} required column(s) present: "
            f"{required_columns}"
        )

        self.logger.info("========== COLUMN VALIDATOR STAGE COMPLETED ==========")

        return df