"""
Interface for all data source connectors
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from common.core.interfaces.job_context import JobContext

class IBaseConnector(ABC):
    """
    Contract for all external data source connections. RESTConnection , JDBCConnection, S3AConnection
    """
    
    @abstractmethod
    def get_connection(self) -> Any:
        """
        Establish and return the connection object.
        """
        pass
    
    @abstractmethod
    def validate_source(self) -> bool:
        """
        Validate if the source is accessible and valid.
        """
        pass
    
    @abstractmethod
    def read(self, context: JobContext, **kwargs) -> Any:
        """
        Read data from the source.
        """
        pass
    
    @abstractmethod
    def write(self, data: Any, context: JobContext, **kwargs) -> None:
        """
        Write data to the sink.
        """
        pass
    
    @abstractmethod
    def close(self) -> None:
        pass
