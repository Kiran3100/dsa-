"""
Interface for injecting domain-specific business logic.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict
from common.core.interfaces.job_context import JobContext

class IDomainProcessor(ABC):
    """
    Contract for injecting domain-specific business logic (Finance, Healthcare, Retail, etc.)
    """
    
    @abstractmethod
    def process(self, context: JobContext) -> JobContext:
        """
        Execute domain-specific logic.
        """
        pass
    
    @abstractmethod
    def validate_rules(self, data: Any, rules: Dict[str, Any]) -> bool:
        """
        Validate domain-specific rules.
        """
        pass
