"""
Interface for all compute engines (Spark, Ray, Flink, Pandas, etc.)
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List

class IDataEngine(ABC):
    """
    Contract for all compute engines. spark, ray, 
    Defines essential operations: initialize, read, write, execute.
    """
    
    @abstractmethod
    def initialize(self) -> None:
        """
        Start the engine and establish connections.
        """
        pass

    @abstractmethod
    def stop(self) -> None:
        """
        Clean shutdown of engine resources.
        """
        pass

    @abstractmethod
    def request_resources(self, config: Dict[str, Any]) -> None:
        """
        Dynamic Resource Scaling hook.
        """
        pass

    @abstractmethod
    def read(self, source_type: str, source_config: Dict[str, Any]) -> Any:
        """
        Read data from source.
        Returns a generic data object (e.g. DataFrame, RDD, Table).
        """
        pass
    
    @abstractmethod
    def write(self, data: Any, target_type: str, target_config: Dict[str, Any]) -> None:
        """
        Write data to target.
        """
        pass
    
    @abstractmethod
    def execute_sql(self, query: str) -> Any:
        """
        Execute a SQL query.
        """
        pass

