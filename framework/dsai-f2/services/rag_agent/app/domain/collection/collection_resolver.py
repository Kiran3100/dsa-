# app/domain/collection/collection_resolver.py

from app.domain.models.collection_context import CollectionContext
from app.domain.models.rag_request import RAGRequest


class CollectionResolver:
    DEFAULT_TEMP_TTL = 86400  # 24 hours

    @classmethod
    def resolve(cls, request: RAGRequest) -> CollectionContext:
        """
        Main entry point to resolve the collection context based on request type.
        """
        if request.request_type in ("injection", "mixed"):
            return cls._resolve_injection_context(request)
        
        if request.request_type == "retrieval":
            return cls._resolve_retrieval_context(request)
        
        # Fallback or default behavior
        return cls._build_shared_context(request)

    @classmethod
    def _resolve_injection_context(cls, request: RAGRequest) -> CollectionContext:
        access_level = cls._detect_access_level(request)

        if access_level == "private":
            return cls._build_user_context(request)
        
        if request.persist:
            return cls._build_shared_context(request)

        return cls._build_temp_context(request)

    @classmethod
    def _resolve_retrieval_context(cls, request: RAGRequest) -> CollectionContext:
        if request.conversation_type == "private":
            return cls._build_user_context(request)
        
        if request.conversation_type == "temp":
            return cls._build_temp_context(request)

        return cls._build_shared_context(request)

    # --- Context Builders (Factories) ---

    @staticmethod
    def _build_user_context(request: RAGRequest) -> CollectionContext:
        return CollectionContext(
            collection_name=f"tenant_{request.tenant_id}_user_{request.user_id}_collection".lower(),
            collection_type="user",
            tenant_id=request.tenant_id,
            user_id=request.user_id,
            ttl_seconds=None,
            ephemeral=False
        )

    @staticmethod
    def _build_shared_context(request: RAGRequest) -> CollectionContext:
        return CollectionContext(
            collection_name=f"tenant_{request.tenant_id}_shared_collection".lower(),
            collection_type="shared",
            tenant_id=request.tenant_id,
            user_id=None,
            ttl_seconds=None,
            ephemeral=False
        )

    @classmethod
    def _build_temp_context(cls, request: RAGRequest) -> CollectionContext:
        return CollectionContext(
            collection_name=f"temp_{request.correlation_id}".lower(),
            collection_type="temp",
            tenant_id=request.tenant_id,
            user_id=request.user_id,
            ttl_seconds=cls.DEFAULT_TEMP_TTL,
            ephemeral=True
        )

    # --- Helpers ---

    @staticmethod
    def _detect_access_level(request: RAGRequest) -> str:
        """Determines if the request involves private data."""
        is_private = any(
            f.access_level and f.access_level.lower() == "private" 
            for f in request.files
        )
        return "private" if is_private else "public"