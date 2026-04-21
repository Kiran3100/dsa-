from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct
from app.infrastructure.vectorstores.base import BaseVectorStore
from qdrant_client.models import Filter
from dotenv import load_dotenv
import os
load_dotenv()



class QdrantVectorStore(BaseVectorStore):

    #def __init__(self, host=os.getenv("QDRANT_HOST"), port=int(os.getenv("QDRANT_PORT"))):
    def __init__(self):
        host=os.getenv("QDRANT_HOST")
        port=os.getenv("QDRANT_PORT")
        self.client = QdrantClient(host=host, port=port)


    def create_collection(self, collection_name, vector_size, metadata_schema=None):
        if self.client.collection_exists(collection_name):
            info = self.client.get_collection(collection_name)
            existing_size = info.config.params.vectors.size

            if existing_size != vector_size:
                raise ValueError(
                    f"Vector size mismatch for collection '{collection_name}'. "
                    f"Expected {vector_size}, found {existing_size}"
                )
            return  #reuse collection safely

        self.client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE
            )
        )


    def upsert(
        self,
        collection_name: str,
        vectors: List[List[float]],
        metadatas: List[Dict[str, Any]],
        ids: List[str]
    ):
        points = [
            PointStruct(
                id=ids[i],
                vector=vectors[i],
                payload=metadatas[i]
            )
            for i in range(len(vectors))
        ]

        self.client.upsert(
            collection_name=collection_name,
            points=points
        )

        print(
            f"[QDRANT] Inserted {len(points)} vectors "
            f"into collection '{collection_name}'"
        )

    def search(
            self,
            collection_name: str,
            query_vector: list,
            top_k: int = 5,
            filters=None
        ):
        if not self.client.collection_exists(collection_name):
            return []

        return self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=top_k,
            query_filter=filters,
            with_payload=True
        )


    def delete_collection(self, collection_name: str):
        self.client.delete_collection(collection_name)

    def collection_exists(self, collection_name: str) -> bool:
        return self.client.collection_exists(collection_name)
