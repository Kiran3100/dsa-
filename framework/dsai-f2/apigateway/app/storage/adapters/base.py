"""
Abstract base class for all storage adapters.
"""
from abc import ABC, abstractmethod


class StorageAdapter(ABC):

    @abstractmethod
    def upload(self, file, destination_path: str) -> str:
        """
        Upload file to storage provider.
        Returns the final file path/URL.
        """
        pass
