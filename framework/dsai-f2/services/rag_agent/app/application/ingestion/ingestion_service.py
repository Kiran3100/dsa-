from app.factories.embedding_factory import EmbeddingFactory
from app.factories.vector_store_factory import VectorStoreFactory
from app.core.app_config import AppConfig


class IngestionService:

    def __init__(self, vector_store_type="qdrant"):
        self.vector_store = VectorStoreFactory.create(vector_store_type)
        self.embedder = EmbeddingFactory.create()

        vector_cfg = AppConfig.get().vector_store["config"]
        self.vector_dimensionality = vector_cfg["vector_size"]

    def ingest(self, collection_name: str, files: list, tenant_id: str, user_id: str):
        # Ensure collection exists
        self.vector_store.create_collection(
            collection_name=collection_name,
            vector_size=self.vector_dimensionality
        )

        from app.application.ingestion.ingestion_pipeline import IngestionPipeline

        pipeline = IngestionPipeline(
            embedder=self.embedder,
            vector_store=self.vector_store
        )
        pipeline.run(collection_name, files, tenant_id, user_id)
