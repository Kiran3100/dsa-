import grpc
import json
import logging
from typing import Dict, Any
import grpc.aio
import asyncio
from clients.channel_pool import channel_pool
from grpc_generated import sentiment_pb2
from grpc_generated import sentiment_pb2_grpc
from config.constants import HOST_DOCKER_INTERNAL,SENTIMENT_CLIENT_PORT
logger = logging.getLogger(__name__)


class SentimentClient:
    """
    SentimentClient is an asynchronous gRPC client used to interact with the
    Sentiment Analysis service.

    Responsibilities:
    - Establishes a connection to the sentiment service using a shared channel pool
    - Sends text data for sentiment analysis using a standardized FlinkEvent request
    - Processes gRPC responses and converts them into Python dictionaries
    - Logs request execution and results for observability

    Key Features:
    - Async support using grpc.aio for non-blocking operations
    - Efficient connection reuse via centralized channel pooling
    - Standardized request format for consistency across multiple services
    - Lightweight response mapping for quick consumption
    - Robust error handling for gRPC and unexpected failures

    Methods:
    - _connect(): Initializes gRPC channel and stub for sentiment service
    - analyze(payload): Sends input text and returns sentiment analysis results
    - close(): Closes the gRPC channel if initialized

    Output Format:
    - correlation_id: Unique identifier for the request
    - overall_sentiment: Predicted sentiment (e.g., Positive, Negative, Neutral)
    - confidence_score: Confidence score of the prediction

    Notes:
    - Designed for integration in async pipelines and microservice architectures
    - Uses protobuf-generated request/response classes
    - Metadata is passed directly without Struct conversion (unlike some other clients)
    """

    def __init__(self, host: str = HOST_DOCKER_INTERNAL, port: int = SENTIMENT_CLIENT_PORT):
        self.address = f"{host}:{port}"
        self.channel = None
        self.stub = None
        self._connect()

    async def _connect(self):
        try:
            channel = await channel_pool.get_channel(self.address)
            self.stub = sentiment_pb2_grpc.SentimentServiceStub(channel)
            logger.info(f"✅ Connected to Sentiment service at {self.address}")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Sentiment service: {e}")
            raise

    async def analyze(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            request = sentiment_pb2.FlinkEvent(
                correlation_id=payload.get("correlation_id", ""),
                user_id=payload.get("user_id", ""),
                user_roles=payload.get("user_roles", []),
                raw_query=payload.get("raw_query", ""),
                label_type=payload.get("label_type", ""),
                metadata=payload.get("metadata", {})
            )

            response = await self.stub.AnalyzeSentiment(request, timeout=30)

            result = {
                "correlation_id": response.correlation_id,
                "overall_sentiment": response.overall_sentiment,
                "confidence_score": response.confidence_score,
            }

            logger.info(f"✅ Sentiment result: {result['overall_sentiment']} ({result['confidence_score']:.4f})")
            return result

        except grpc.RpcError as e:
            logger.error(f"❌ gRPC call failed: {e.code()} - {e.details()}")
            raise
        except Exception as e:
            logger.error(f"❌ Sentiment analysis failed: {e}")
            raise

    def close(self):
        if self.channel:
            self.channel.close()
            logger.info("Sentiment gRPC channel closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()