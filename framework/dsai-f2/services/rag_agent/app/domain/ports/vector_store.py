# app/domain/ports/vector_store.py

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class VectorStore(ABC):

    @abstractmethod
    def create_collection(
        self,
        collection_name: str,
        vector_size: int,
        metadata_schema: Dict[str, Any] | None = None
    ):
        """Create collection if it does not exist"""
        pass

    @abstractmethod
    def upsert(
        self,
        collection_name: str,
        vectors: List[List[float]],
        metadatas: List[Dict[str, Any]],
        ids: List[str]
    ):
        """Insert or update vectors"""
        pass

    @abstractmethod
    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        top_k: int = 5,
        filters: Dict[str, Any] | None = None
    ) -> List[Dict[str, Any]]:
        """Search similar vectors"""
        pass

    @abstractmethod
    def delete_collection(self, collection_name: str):
        """Delete entire collection (used for temp TTL cleanup)"""
        pass

    @abstractmethod
    def collection_exists(self, collection_name: str) -> bool:
        pass
