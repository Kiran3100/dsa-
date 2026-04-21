"""
Dynamic pipeline chain builder (LEGO Logic)
"""
from typing import List, Dict, Any, Type
import time
from common.core.interfaces.base_plugin import IBaseComponent
from common.core.interfaces.job_context import JobContext

class PipelineChainBuilder:
    """
    Dynamically builds and executes transformation stage sequences.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize with pipeline configuration.
        """
        self.config = config
        self.stage_registry: Dict[str, Type[IBaseComponent]] = {}
        self.active_stages: List[str] = self.config.get('active_stages', [])
        self.stage_overrides: Dict[str, Dict] = self.config.get('stage_overrides', {})
    
    def register_stage(self, stage_name: str, stage_class: Type[IBaseComponent]) -> None:
        """
        Register a transformation stage.
        """
        if stage_name in self.stage_registry:
            raise ValueError(f"Stage '{stage_name}' already registered")
        self.stage_registry[stage_name] = stage_class
    
    def build_chain(self) -> List[IBaseComponent]:
        """
        Construct the pipeline in order from configuration.
        """
        chain = []
        for stage_name in self.active_stages:
            if stage_name not in self.stage_registry:
                raise ValueError(f"Stage '{stage_name}' not registered.")
            
            stage_config = self.stage_overrides.get(stage_name, {})
            # Instantiate stage
            stage_instance = self.stage_registry[stage_name](stage_config)
            chain.append(stage_instance)
        return chain
    
    def execute_chain(self, initial_context: JobContext) -> JobContext:
        """
        Execute all stages in sequence.
        """
        chain = self.build_chain()
        context = initial_context
        
        for idx, stage in enumerate(chain):
            # start_time = time.time()
            # In a real implementation, we would use telemetry handle here
            context = stage.run(context)
            # duration = time.time() - start_time
            
        return context
