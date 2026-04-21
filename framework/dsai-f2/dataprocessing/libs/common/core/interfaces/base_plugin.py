"""
Interface for all transformation stage plugins
"""
from abc import ABC, abstractmethod
from typing import Dict, Any
from common.core.interfaces.job_context import JobContext

class IBaseComponent(ABC):
    """
    Hook for all transformation stages.
    """
    
    @abstractmethod
    def run(self, context: JobContext) -> JobContext:
        """
        Transform data with full job context.
        Returns the new context with updated data.
        """
        pass
    
    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """
        Validate stage-specific configuration.
        """
        pass
