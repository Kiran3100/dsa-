from abc import ABC, abstractmethod
from typing import Any, Dict, Generator

class UnstructuredSource(ABC):
    """
    Interface for unstructured data sources (Files, Bytes).
    """

    @abstractmethod
    def list_files(self, path: str, pattern: str = None) -> Generator[str, None, None]:
        """List files in the source path."""
        pass

    @abstractmethod
    def read_file(self, file_path: str) -> Any:
        """Read a single file's content."""
        pass    
