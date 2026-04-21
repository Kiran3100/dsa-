from fastapi import APIRouter, HTTPException

from app.api.v1.schemas.pyflink_payload import PyFlinkPayload
from app.adapters.pyflink_adapter import PyFlinkRequestAdapter
from app.api.mappers.rag_response_mapper import RagToAIFrameworkResponseMapper
from app.application.rag_application_service import RAGApplicationService
import traceback

router = APIRouter()

# Create once (stateless, safe to reuse)
rag_app_service = RAGApplicationService()


@router.post("/rag/v1/query")
async def rag_query(payload: PyFlinkPayload):
    """
    Entry point for RAG requests.
    Controller responsibilities ONLY:
    - Validate request
    - Adapt payload
    - Call application service
    - Format response
    """

    try:
        # 1️. Convert external payload → internal domain request
        rag_request = PyFlinkRequestAdapter.adapt(
            payload.model_dump()
        )

        # 2️. Delegate ALL business logic to application layer
        result = rag_app_service.handle(rag_request)
       
        # 3️. Build response (thin mapping only)
        if result.get("collection") is not None:
            response = {
                "status": "SUCCESS",
                "correlation_id": rag_request.correlation_id,
                "collection": {
                    "name": result['collection']['name'],
                    "type": result['collection']['type'],
                    "ephemeral": result['collection']['emhemeral'],
                    "ttl_seconds": result['collection']['ttl_seconds']
                }
            }
        else:
            response = {
                "status": "FAILED",
                "correlation_id": rag_request.correlation_id,
            }

        # 4️. Attach retrieval info (if present)
        if result.get("retrieval") is not None:
            response.update({
                "hits_count": len(result["retrieval"]["hits"])
                #"context": result["retrieval"]["context"]
            })

        # 5️. Attach LLM answer (if present)
        if result.get("answer") is not None:
            response["answer"] = result["answer"]

        return response

    except ValueError as ve:
        # Known validation / business errors
        raise HTTPException(
            status_code=400,
            detail=str(ve)
        )

    except Exception as e:
        # Unknown failures → internal error
        print(" RAG INTERNAL ERROR:",  traceback.format_exc())
        print(traceback.print_exc())
        raise HTTPException(
            status_code=500,
            detail="Internal RAG service error"
        )
    
@router.post("/rag/v1/process")
def process(payload: dict):
    try:
        rag_request = PyFlinkRequestAdapter.adapt(payload)
        rag_result = rag_app_service.handle(rag_request)

        return RagToAIFrameworkResponseMapper.success(
            rag_request,
            rag_result
        )

    except Exception as e:
        return RagToAIFrameworkResponseMapper.failure(
            rag_request,
            e
        )

