# app/adapters/pyflink_adapter.py

from typing import List
from app.domain.models.rag_request import RAGRequest
from app.domain.models.file_meta import FileMeta


class PyFlinkRequestAdapter:

    @staticmethod
    def adapt(payload: dict) -> RAGRequest:
        """
        Convert pyFlink JSON payload into internal RAGRequest
        """

        user_info = payload.get("user_info", {})
        identity = user_info.get("identity", {})

        files_payload = payload.get("files", []) or []
        files: List[FileMeta] = []

        for f in files_payload:
            files.append(
                FileMeta(
                    file_name=f.get("file_name"),
                    file_type=f.get("file_type"),
                    size=f.get("size"),
                    file_path=f.get("file_path"),
                    content=f.get("content"),
                    access_level=f.get("access_level"),
                    storage_provider_id=f.get("storage_provider_id")
                )
            )

        query = None
        #if payload.get("result", {}):
        #    query = payload.get("result", {}).get("message")

        print("Payload raw_text_query :", payload.get('raw_text_query'))

        if payload.get('raw_text_query') is not None:
            query = payload.get('raw_text_query')
        
        if payload.get('conversation_type') is not None:
            conversation_type = payload.get('conversation_type')
        else:
            conversation_type = "public"  # default to public if not provided

        request_type = PyFlinkRequestAdapter._detect_request_type(
            query=query,
            files=files
        )

        return RAGRequest(
            correlation_id=payload["correlation_id"],
            tenant_id=identity.get("tenant_id"),
            user_id=identity.get("user_id"),
            user_name=identity.get("name"),
            user_email=identity.get("email"),
            query=query,
            files=files,
            persist=bool(files),  # v1 assumption: files => persist
            conversation_type=conversation_type,
            request_type=request_type,
            raw_payload=payload
        )

    @staticmethod
    def _detect_request_type(query, files) -> str:
        if files and query:
            return "mixed"
        if files:
            return "injection"
        return "retrieval"
