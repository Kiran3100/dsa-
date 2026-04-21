"""
Replaces: @app.get("/health") from app/main.py
"""
from fastapi import APIRouter, Request
from kafka import KafkaAdminClient

router = APIRouter()


@router.get("")
async def health_check(request: Request):
    """Public gateway health check — verifies Kafka connectivity."""
    kafka_boot = request.app.state.kafka_boot
    producer   = request.app.state.producer

    try:
        if producer is None:
            return {
                "status":          "starting",
                "kafka_connected": False,
                "kafka_bootstrap": kafka_boot,
            }

        admin  = KafkaAdminClient(bootstrap_servers=kafka_boot)
        topics = admin.list_topics()
        admin.close()

        return {
            "status":            "healthy",
            "kafka_connected":   True,
            "kafka_bootstrap":   kafka_boot,
            "available_topics":  len(topics),
        }
    except Exception as e:
        return {
            "status":          "unhealthy",
            "kafka_connected": False,
            "kafka_bootstrap": kafka_boot,
            "error":           str(e),
        }
