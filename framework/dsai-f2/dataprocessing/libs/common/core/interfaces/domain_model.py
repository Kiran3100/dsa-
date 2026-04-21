"""
Interface for domain models
"""
from abc import ABC, abstractmethod
from typing import Dict, Any

class IBaseDomainModel(ABC):
    """
    Contract for business entities.
    """
    
    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """
        Serialize model to dictionary.
        """
        pass
    
    @classmethod
    @abstractmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'IBaseDomainModel':
        """
        Deserialize model from dictionary.
        """
        pass
    
    @abstractmethod
    def validate(self) -> bool:
        """
        Validate business rules.
        """
        pass
