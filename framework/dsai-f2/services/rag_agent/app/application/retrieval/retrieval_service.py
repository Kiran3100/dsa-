from app.factories.embedding_factory import EmbeddingFactory
from app.factories.vector_store_factory import VectorStoreFactory
from app.domain.models.retrieval_result import RetrievalResult
from app.application.retrieval.context_builder import build_context
from qdrant_client.models import Filter, FieldCondition, MatchValue
from app.application.retrieval.filter_builder import QdrantFilterBuilder
from app.application.rerank.rerank_service import RerankService


class RetrievalService:

    def __init__(self, vector_store_type="qdrant"):
        self.vector_store = VectorStoreFactory.create(vector_store_type)
        self.embedder = EmbeddingFactory.create()
        self.rerank_service = RerankService()

    def retrieve(
        self,
        collection_name: str,
        query: str,
        conversation_type: str,
        tenant_id: str,
        user_id: str | None,
        top_k: int = 5
        ) -> dict:

        # 1. Embed query
        query_vector =  self.embedder.embed([query])[0]

        # 2. Collection guard
        if not self.vector_store.collection_exists(collection_name):
            return {"context": "", "hits": []}

        # 3. Metadata filter
        qdrant_filter = QdrantFilterBuilder.build_qdrant_filter(
                            tenant_id=tenant_id,
                            user_id=user_id,
                            conversation_type=conversation_type
                    )

        # 4. Vector search with filter
        results = self.vector_store.search(
            collection_name=collection_name,
            query_vector=query_vector,
            top_k=top_k,
            filters=qdrant_filter
        )
        

        # 5. Normalize
        retrieval_results = [
            RetrievalResult(
                id=str(r.id),
                score=r.score,
                payload=r.payload or {}
            )
            for r in results
        ]

        reranked_results = self.rerank_service.rerank(
            query=query,
            retrieved_chunks=retrieval_results,
            top_k=5
        )

        final_results = (
            reranked_results
            if reranked_results
            else retrieval_results
        )


        if not final_results:
            print("==== RETRIEVAL DEBUG ====")
            print("Collection:", collection_name)
            print("Tenant:", tenant_id)
            print("User:", user_id)
            print("Hits: 0")
            
            return {
                "context": "",
                "hits": []
            }

        context = build_context(final_results)

        # print("==== RETRIEVAL DEBUG ====")
        # print("Collection:", collection_name)
        # print("Tenant:", tenant_id)
        # print("User:", user_id)
        # print("Hits:", len(final_results))
        # print("Context Preview:", context[:300])

        return {
            "context": context,
            "hits": final_results
        }
    


