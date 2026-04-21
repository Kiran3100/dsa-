from datetime import datetime


class RagToAIFrameworkResponseMapper:

    @staticmethod
    def success(rag_request, rag_result):
        return {
            "correlation_id": rag_request.correlation_id,
            "response_timestamp": datetime.utcnow().isoformat(),
            "status": "SUCCESS",
            "result_type": "text",

            "user_info": {
                "identity": {
                    "user_id": rag_request.user_id,
                    "tenant_id": rag_request.tenant_id
                }
            },

            "result": {
                "message": rag_result.get("answer")
            },

            "source_citations": [
                {
                    "source_id": hit.id,
                    "source_type": "vector_db",
                    "metadata": hit.payload
                }
                for hit in rag_result.get("retrieval", {}).get("hits", [])
            ]
        }

    @staticmethod
    def failure(rag_request, error: Exception):
        return {
            "correlation_id": rag_request.correlation_id,
            "response_timestamp": datetime.utcnow().isoformat(),
            "status": "FAILURE",
            "result_type": "error",
            "errors": [
                {
                    "field": "rag_processing",
                    "issue": str(error)
                }
            ]
        }
