# clients/vision_client.py
import grpc
import logging
from typing import Dict, Any
import grpc.aio
import asyncio
from clients.channel_pool import channel_pool
from grpc_generated import vision_pb2
from grpc_generated import vision_pb2_grpc
from google.protobuf.struct_pb2 import Struct
from config.constants import HOST_DOCKER_INTERNAL, VISION_CLIENT_PORT
logger = logging.getLogger(__name__)


class VisionClient:
    """
    VisionClient is an asynchronous gRPC client used to interact with the
    Vision/OCR service for extracting text and metadata from files.

    Responsibilities:
    - Establishes a connection to the Vision service using a shared channel pool
    - Sends file or query data for text extraction (OCR) using a standardized FlinkEvent request
    - Converts metadata into protobuf Struct format for compatibility
    - Processes gRPC responses and formats them into Python dictionaries
    - Logs connection status, processing results, and errors for observability

    Key Features:
    - Async communication using grpc.aio for efficient non-blocking calls
    - Reuses connections via centralized channel pooling
    - Supports larger timeout for OCR operations (due to processing time)
    - Standardized request/response structure across services
    - Robust error handling for gRPC and unexpected failures

    Methods:
    - _connect(): Initializes gRPC channel and stub for Vision service
    - extract(payload): Sends input data and returns extracted text and file metadata
    - close(): Closes the gRPC channel if initialized

    Output Format:
    - correlation_id: Unique identifier for the request
    - extracted_text: Text extracted from the input file
    - file_name: Name of the processed file
    - file_type: Type/format of the file (e.g., PDF, image)
    - char_count: Number of characters extracted
    - success: Boolean indicating if extraction was successful
    - error: Error message (if any)

    Notes:
    - Designed for OCR and document processing workflows in async pipelines
    - Uses protobuf-generated classes for request and response handling
    - Metadata is passed as Struct for flexibility in dynamic fields
    """

    def __init__(self, host: str = HOST_DOCKER_INTERNAL, port: int = VISION_CLIENT_PORT):
        self.address = f"{host}:{port}"
        self.channel = None
        self.stub = None
        self._connect()

    async def _connect(self):
        try:
            channel = await channel_pool.get_channel(self.address)
            self.stub = vision_pb2_grpc.VisionServiceStub(channel)
            logger.info(f"✅ Connected to Vision service at {self.address}")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Vision service: {e}")
            raise

    async def extract(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            meta = Struct()
            meta.update(payload.get("metadata", {}))
            logger.info("meta",meta)
            request = vision_pb2.FlinkEvent(
                correlation_id=payload.get("correlation_id", ""),
                user_id=payload.get("user_id", ""),
                user_roles=payload.get("user_roles", []),
                raw_query=payload.get("raw_query", ""),
                label_type=payload.get("label_type", ""),
                metadata=meta
            )

            response = await self.stub.ExtractText(request, timeout=60)  # longer timeout for OCR

            return {
                "correlation_id": response.correlation_id,
                "extracted_text": response.extracted_text,
                "file_name": response.file_name,
                "file_type": response.file_type,
                "char_count": response.char_count,
                "success": response.success,
                "error": response.error or None
            }

        except grpc.RpcError as e:
            logger.error(f"❌ Vision gRPC call failed: {e.code()} - {e.details()}")
            raise
        except Exception as e:
            logger.error(f"❌ Vision extraction failed: {e}")
            raise

    def close(self):
        if self.channel:
            self.channel.close()
            logger.info("Vision gRPC channel closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()