from fastapi import APIRouter
from datetime import datetime
import os

from qdrant_client import QdrantClient

router = APIRouter()


@router.get("/health", tags=["Health"])
def health_check():
    status = {
        "status": "UP",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {}
    }

    # ---- Qdrant Check ----
    try:
        client = QdrantClient(
            host=os.getenv("QDRANT_HOST"),
            port=int(os.getenv("QDRANT_PORT", "6333"))
        )
        client.get_collections()
        status["checks"]["qdrant"] = "UP"
    except Exception as e:
        status["checks"]["qdrant"] = f"DOWN: {str(e)}"
        status["status"] = "DEGRADED"

    return status
