"""
Factory module for creating stage instances with Override Support.
"""
from typing import Dict, Any
from .stage_registry import StageRegistry
from ..utils.logger import get_logger

logger = get_logger("StageFactory")

class StageFactory:
    """
    Factory to create stage instances. 
    It checks for job-level overrides before instantiating from Registry.
    """
    
    @staticmethod
    def create_stage(stage_type: str, stage_context: Any,inline_params=None):
        """
        Create a stage instance with configuration and context.
        
        Args:
            stage_type: The alias of the stage (e.g., 'null_handler')
            stage_context: The StageContext object (Spark + Global Config)
        """
        logger.info(f"🔍 Factory requested to create stage: '{stage_type}'")
        # 1. Look for Overrides (Power Feature)
        # Allows replacing a standard stage with a custom one via YAML
        full_config = stage_context.config
        overrides = full_config.get("stage_overrides", {})
        final_class_key = overrides.get(stage_type, stage_type)

        if final_class_key != stage_type:
            logger.info(f"🔄 Stage Override: '{stage_type}' -> '{final_class_key}'")

        # 2. Get the Class from Registry
        # This is where the @StageRegistry.register decorator pays off
        stage_class = StageRegistry.get_stage_class(final_class_key)
        
        # 3. Get Stage-Specific Parameters from YAML
        # Expected YAML Structure:
        # stage_params:
        #   null_handler:
        #     columns: ["age", "salary"]
        #     value: 0
        stage_params = full_config.get("stage_params", {}).get(stage_type, {})

        if inline_params:
            logger.debug(f"Inline params detected for {stage_type}: {inline_params}")
            stage_params.update(inline_params)

        # 4. Instantiate (Injection)
        # Every stage gets its local params and the global context
        logger.debug(f"🛠️ Instantiating {final_class_key} with params: {stage_params}")
        return stage_class(stage_params, stage_context)