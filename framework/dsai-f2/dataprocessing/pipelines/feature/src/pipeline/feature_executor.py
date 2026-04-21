"""
FeatureExecutor — Pipeline Stage Orchestrator

Executes pipeline stages sequentially. Handles the case where a stage
receives None input and returns None — this is a valid "skip" state for
stages that require data but are positioned early in the pipeline.

KEY BEHAVIOUR:
  - If df is None AND stage returns None → skip, continue (not an error)
  - If df is NOT None AND stage returns None → raise ValueError (data was lost)
  - This allows stages like stats_validator to gracefully no-op when called
    before any data-producing stage (e.g. silver_reader_stage).

NOTE: The correct fix is to remove the stages: block from base_config.yaml
so that data_health_check never runs before silver_reader_stage.
This skip-logic is the defensive fallback.
"""

from src.utils.logger import Logger
from src.pipeline.feature_registry import FeatureRegistry


class FeatureExecutor:
    """
    The Engine Driver.
    Executes feature pipeline stages sequentially with validation.
    """

    def __init__(self, context):
        self.context  = context
        self.config   = context.get_config()
        self.registry = FeatureRegistry()

    def execute(self, df):
        """
        Execute all stages in sequence.

        Args:
            df: Initial DataFrame (None for the first stage — silver_reader reads data)

        Returns:
            Final DataFrame after all stages complete.
        """
        try:
            Logger.info("🚀 Starting Feature Execution Engine...")

            stages = self.config.get("stages", [])

            if not stages:
                Logger.info("ℹ No stages defined — returning input DataFrame.")
                return df

            Logger.info(f"📋 Total stages to execute: {len(stages)}")

            for stage in stages:

                stage_name   = stage.get("name",   "unknown")
                stage_type   = stage.get("type")
                stage_params = stage.get("params",  {})

                Logger.info(
                    f"⚙ Executing Stage: [{stage_name}] | Type: {stage_type}"
                )

                if stage_type is None:
                    Logger.warning(
                        f"⚠ Stage '{stage_name}' has no type — skipping."
                    )
                    continue

                processor_class = self.registry.get(stage_type)

                if processor_class is None:
                    raise ValueError(
                        f"Processor not found for type: '{stage_type}'"
                    )

                processor = processor_class(self.context, stage_params)

                # ── Record input state before calling process ─────────────────
                input_was_none = (df is None)

                # ── Execute stage ─────────────────────────────────────────────
                result_df = processor.process(df)

                # ── Handle None return ────────────────────────────────────────
                if result_df is None:
                    if input_was_none:
                        # Input was None and output is None:
                        # This stage had no data to work with (e.g. stats_validator
                        # called before silver_reader). Skip it — not an error.
                        # The REAL fix is removing stages: from base_config.yaml
                        # so this situation never arises.
                        Logger.warning(
                            f"⚠️  Stage [{stage_name}] received None input and "
                            f"returned None — skipping (no data yet)."
                        )
                        continue   # df remains None, next stage will also skip or produce data
                    else:
                        # Input was a real DataFrame but stage returned None:
                        # This is a genuine bug in the stage — fail loudly.
                        Logger.error(
                            f"❌ Stage [{stage_name}] returned None! "
                            f"Input had data — this is a stage implementation bug."
                        )
                        raise ValueError(
                            f"Stage '{stage_name}' returned None despite having "
                            f"a valid input DataFrame. Check the stage code."
                        )

                # ── Valid result — update df ──────────────────────────────────
                df = result_df
                Logger.info(f"✅ Completed Stage: [{stage_name}]")

            # ── Final validation ──────────────────────────────────────────────
            if df is None:
                Logger.error(
                    "❌ Final DataFrame is None after all stages completed.\n"
                    "  This means no stage produced any data.\n"
                    "  Check that silver_reader_stage is in pricing_feature_pipeline.yaml"
                    " and base_config.yaml has NO stages: block."
                )
                raise ValueError(
                    "Pipeline ended with None DataFrame — "
                    "silver_reader_stage never ran or returned None."
                )

            Logger.info(
                f"🎯 Feature Execution Completed Successfully. "
                f"Final column count: {len(df.columns)}"
            )

            return df

        except Exception as e:
            Logger.error(f"❌ ❌ Feature Execution failed: {str(e)}")
            raise