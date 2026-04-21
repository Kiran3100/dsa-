"""
Builder to construct the pipeline execution sequence using the StageRegistry.
"""

from typing import List, Tuple
from .stage_factory import StageFactory
from .pipeline_executor import PipelineExecutor
from ..processors.base.stage_context import StageContext
from ..utils.logger import get_logger

logger = get_logger("PipelineBuilder")


class PipelineBuilder:
    """
    Responsible for building the pipeline by instantiating stages
    based on YAML configuration.
    """

    def __init__(self, runtime_context, execution_tracker):
        self.runtime_context = runtime_context
        self.execution_tracker = execution_tracker
        self.config = runtime_context.config
        self.factory = StageFactory()

    def _debug_registry(self):
        from .stage_registry import StageRegistry
        registered_stages = list(StageRegistry._registry.keys())
        logger.info(f"Registered stages at PipelineBuilder start: {registered_stages}")

    def build(self) -> Tuple[PipelineExecutor, List]:

        stage_context = StageContext(
            spark=self.runtime_context.spark,
            config=self.config,
            runtime_context=self.runtime_context
        )

        stages_config = self.config.get("stages", [])
        if not stages_config and isinstance(self.config.get("pipeline"), dict):
            stages_config = self.config["pipeline"].get("stages", [])

        if not stages_config:
            logger.error("❌ No stages defined in the pipeline configuration!")
            raise ValueError("Pipeline configuration must contain a 'stages' list.")

        logger.info(f"🏗️ Building pipeline with {len(stages_config)} stages.")

        initialized_stages = []

        for stage_entry in stages_config:

            # ── Format 1: simple string ────────────────────────────────
            if isinstance(stage_entry, str):

                # ✅ NEW — resolve {{source_stage}} template
                if stage_entry.startswith("{{") and stage_entry.endswith("}}"):
                    var_name   = stage_entry[2:-2].strip()
                    stage_type = self.config.get(var_name)

                    if not stage_type:
                        raise ValueError(
                            f"Pipeline template '{stage_entry}' not resolved.\n"
                            f"  Add '{var_name}: <stage_name>' to your job YAML.\n"
                            f"  Example: source_stage: jdbc_ingestion"
                        )
                    logger.info(
                        f"🔁 Resolved template '{stage_entry}' → '{stage_type}'"
                    )
                else:
                    stage_type = stage_entry   # ← no change for normal stages

                inline_params = {}

            # ── Format 2: dict with inline params ─────────────────────
            elif isinstance(stage_entry, dict):
                stage_type    = list(stage_entry.keys())[0]
                inline_params = stage_entry[stage_type] or {}

            else:
                logger.error(f"❌ Invalid stage configuration: {stage_entry}")
                raise ValueError(f"Invalid stage configuration: {stage_entry}")

            if stage_type.lower() == "skip":
                logger.info(f"⏭️ Skipping dynamically resolved stage placeholder: 'skip'")
                continue

            logger.debug(f"Preparing stage: {stage_type}")
            logger.debug(f"Inline parameters: {inline_params}")

            try:
                stage_obj = self.factory.create_stage(
                    stage_type=stage_type,
                    stage_context=stage_context,
                    inline_params=inline_params
                )
                initialized_stages.append(stage_obj)
                logger.info(f"✅ Stage '{stage_type}' initialized successfully.")

            except Exception as e:
                logger.error(f"❌ Failed to initialize stage '{stage_type}': {str(e)}")
                raise

        executor = PipelineExecutor(
            runtime_context=self.runtime_context,
            execution_tracker=self.execution_tracker
        )

        logger.info("🚀 Pipeline successfully built and ready for execution.")
        return executor, initialized_stages