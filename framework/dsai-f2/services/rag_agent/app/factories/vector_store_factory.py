from app.infrastructure.vectorstores.qdrant_store import QdrantVectorStore


class VectorStoreFactory:

    @staticmethod
    def create(store_type: str):
        store_type = store_type.lower()

        if store_type == "qdrant":
            return QdrantVectorStore()

        raise ValueError(f"Unsupported vector store: {store_type}")
