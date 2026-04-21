import grpc
import logging
from typing import Dict, Any
import grpc.aio
import asyncio
from clients.channel_pool import channel_pool
from grpc_generated import anomaly_pb2
from grpc_generated import anomaly_pb2_grpc
from google.protobuf.struct_pb2 import Struct
from config.constants import HOST_DOCKER_INTERNAL,ANOMALY_CLIENT_PORT
logger = logging.getLogger(__name__)

class AnomalyClient:
    
    """
    AnomalyClient is an asynchronous gRPC client used to communicate with the
    Anomaly Detection Service.

    Responsibilities:
    - Establishes a connection to the anomaly service using a shared channel pool
    - Sends event data (FlinkEvent) for anomaly detection
    - Converts Python dictionaries into protobuf Struct format for metadata
    - Handles gRPC responses and formats them into Python dictionaries
    - Logs success and failure states for observability

    Key Features:
    - Async support using grpc.aio
    - Reusable connection via channel pooling
    - Standardized request structure across services
    - Robust error handling for gRPC and general exceptions

    Methods:
    - _connect(): Initializes gRPC channel and stub
    - detect(payload): Sends data for anomaly detection and returns result
    - close(): Closes the gRPC channel
    """
    def __init__(self, host: str = HOST_DOCKER_INTERNAL, port: int = ANOMALY_CLIENT_PORT):
        self.address = f"{host}:{port}"
        self.channel = None
        self.stub = None
        self._connect()

    async def _connect(self):
        try:
            channel = await channel_pool.get_channel(self.address)
            self.stub = anomaly_pb2_grpc.AnomalyServiceStub(channel)
            logger.info(f"✅ Connected to Anomaly service at {self.address}")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Anomaly service: {e}")
            raise

    async def detect(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Build metadata Struct — anomaly_features lives inside metadata
            meta = Struct()
            meta.update(payload.get("metadata", {}))

            # Uniform FlinkEvent request — same pattern as all other clients
            request = anomaly_pb2.FlinkEvent(
                correlation_id=payload.get("correlation_id", ""),
                user_id=payload.get("user_id", ""),
                user_roles=payload.get("user_roles", []),
                raw_query=payload.get("raw_query", ""),
                label_type=payload.get("label_type", ""),
                metadata=meta
            )

            response = await self.stub.DetectAnomaly(request, timeout=30)

            details = dict(response.details) if response.details else {}

            result = {
                "correlation_id": response.correlation_id,
                "is_anomaly": response.is_anomaly,
                "primary_metric": response.primary_metric,
                "anomaly_score": response.anomaly_score,
                "details": details
            }

            logger.info(f"✅ Anomaly result | is_anomaly={result['is_anomaly']} | score={result['anomaly_score']:.4f}")
            return result

        except grpc.RpcError as e:
            logger.error(f"❌ gRPC call failed: {e.code()} - {e.details()}")
            raise
        except Exception as e:
            logger.error(f"❌ Anomaly detection failed: {e}")
            raise

    def close(self):
        if self.channel:
            self.channel.close()
            logger.info("Anomaly gRPC channel closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()