from app.domain.collection.collection_resolver import CollectionResolver
from app.application.ingestion.ingestion_service import IngestionService
from app.application.retrieval.retrieval_service import RetrievalService
from app.application.llm.llm_service import LLMService

from app.application.telemetry.telemetry_service import TelemetryService
from app.infrastructure.telemetry.jsonl_store import JsonlTelemetryStore
from app.domain.models.telemetry import (
    RetrievalTelemetry,
    RerankTelemetry,
    LlmTelemetry
)

import time


class RAGApplicationService:
    """
    Orchestrates the full RAG lifecycle:
    - Ingestion
    - Retrieval (with metadata filtering)
    - Reranking
    - LLM answer generation
    - Telemetry capture
    """

    def __init__(self):
        self.ingestion_service = IngestionService()
        self.retrieval_service = RetrievalService()
        self.llm_service = LLMService()
        # Telemetry (append-only, non-blocking)
        self.telemetry = TelemetryService(store=JsonlTelemetryStore())
        

    def handle(self, rag_request):
        """
        Main entry point for RAG requests.
        """

        # 1️. Resolve collection context
        collection_ctx = CollectionResolver.resolve(rag_request)
    
    
        # 2️. Ingestion
        if rag_request.request_type in ("injection", "mixed"):
            self.ingestion_service.ingest(
                collection_name=collection_ctx.collection_name,
                files=rag_request.files,
                tenant_id=rag_request.tenant_id,
                user_id=rag_request.user_id
            )

        retrieval_output = None
        answer = None

        # 3️. Retrieval + Rerank + LLM
        if rag_request.request_type in ("retrieval", "mixed"):

            # ---- Retrieval (vector + metadata filtering) ----
            retrieval_output = self.retrieval_service.retrieve(
                collection_name=collection_ctx.collection_name,
                query=rag_request.query,
                conversation_type=rag_request.conversation_type,
                tenant_id=rag_request.tenant_id,
                user_id=rag_request.user_id
            )

            if not retrieval_output["hits"]:
                return {
                    "retrieval": retrieval_output,
                    "answer": "Something wrong, I don't have any relevant information to answer the question."
                }

            # ---- Telemetry: Retrieval ----
            self.telemetry.log_retrieval(
                RetrievalTelemetry(
                    correlation_id=rag_request.correlation_id,
                    tenant_id=rag_request.tenant_id,
                    user_id=rag_request.user_id,
                    query=rag_request.query,
                    retrieved_chunk_ids=[r.id for r in retrieval_output["hits"]],
                    retrieval_scores=[r.score for r in retrieval_output["hits"]]
                )
            )

            # ---- Telemetry: Rerank (if applied) ----
            if "rerank" in retrieval_output:
                self.telemetry.log_rerank(
                    RerankTelemetry(
                        correlation_id=rag_request.correlation_id,
                        original_order=retrieval_output["rerank"]["original_order"],
                        reranked_order=retrieval_output["rerank"]["reranked_order"],
                        rerank_scores=retrieval_output["rerank"]["scores"]
                    )
                )

            # ---- LLM Answer Generation ----
            llm_start = time.time()

            answer = self.llm_service.generate_answer(
                query=rag_request.query,
                context=retrieval_output["context"]
            )

            llm_latency_ms = int((time.time() - llm_start) * 1000)

            
            # ---- Telemetry: LLM ----
            self.telemetry.log_llm(
                LlmTelemetry(
                    correlation_id=rag_request.correlation_id,
                    model=self.llm_service.model,
                    prompt_tokens=None,        # can be filled later
                    completion_tokens=None,
                    latency_ms=llm_latency_ms,
                    answer=answer
                )
            )

        # 4️. Final response
        return {
            "collection": {
                "name": collection_ctx.collection_name,
                "type": collection_ctx.collection_type,
                "emhemeral": collection_ctx.ephemeral,
                "ttl_seconds": collection_ctx.ttl_seconds
            },
            "retrieval": retrieval_output,
            "answer": answer
        }
