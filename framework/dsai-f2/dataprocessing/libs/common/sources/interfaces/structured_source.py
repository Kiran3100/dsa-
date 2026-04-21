from abc import ABC, abstractmethod
from typing import Any, Dict, Iterator

class StructuredSource(ABC):
    """
    Interface for structured data sources (Databases, API responses with schema).
    """

    @abstractmethod
    def read(self, query: str = None, options: Dict[str, Any] = None) -> Any:
        """
        Read data from the source. 
        Returns a dataframe-like object (Spark/Pandas) or an iterator.
        """
        pass
