"""
Vision (OCR/Text Extraction) gRPC Service

This module implements a gRPC-based Vision service responsible for extracting
text content from files or URLs using OCR and document parsing utilities.

Overview:
- Exposes VisionService with ExtractText RPC
- Accepts file paths or URLs via request metadata
- Supports text extraction from local files and remote resources
- Returns extracted text along with metadata (file type, character count)
- Integrates OpenTelemetry for observability (metrics + tracing)

Key Components:
- VisionService: gRPC servicer handling text extraction requests
- extract_text_from_file: Extracts text from local files (PDF, image, etc.)
- extract_text_from_url: Extracts text from remote URLs
- grpc.server: Multi-threaded server for concurrent processing
- OpenTelemetry: Captures request latency and request count

Core Flow:
1. Receive ExtractText request with correlation_id and metadata
2. Extract file_path from metadata.files.filePath
3. Determine source type (local file or URL)
4. Perform text extraction using appropriate service
5. Compute metadata (file type, character count)
6. Return structured VisionResponse
"""
import grpc
import logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time
from app.proto import vision_pb2
from app.proto import vision_pb2_grpc
from app.services.vision_service import extract_text_from_file, extract_text_from_url
from app.config.constants import GRPC_HOST, GRPC_PORT
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from otel import setup_otel, get_tracer,get_meter
setup_otel("topic-agent")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - Vision - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)
meter  = get_meter(__name__)

# ✅ Define histogram once at module level — records response time distribution
request_duration = meter.create_histogram(
    name="grpc.server.duration",
    description="gRPC request duration in milliseconds",
    unit="ms"
)

# ✅ Optional — count total requests
request_counter = meter.create_counter(
    name="grpc.server.requests.total",
    description="Total number of gRPC requests received"
)

# ✅ Define histogram once at module level — records response time distribution
request_duration = meter.create_histogram(
    name="grpc.server.duration",
    description="gRPC request duration in milliseconds",
    unit="ms"
)

# ✅ Optional — count total requests
request_counter = meter.create_counter(
    name="grpc.server.requests.total",
    description="Total number of gRPC requests received"
)

class VisionService(vision_pb2_grpc.VisionServiceServicer):

    def ExtractText(self, request, context):
        start = time.time()

        logger.info(f"[➡️ Vision] Request ID: {request.correlation_id}")

        # ✅ Extract file_path from metadata.files.filepath
        try:
            file_path = request.metadata["files"]["filePath"]
        except (KeyError, TypeError, ValueError):
            file_path = None 

        if not file_path:
            logger.error("❌ file_path not found in metadata.files.filepath")
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("file_path not found. Expected metadata.files.filepath")
            return vision_pb2.VisionResponse(
                correlation_id=request.correlation_id,
                success=False,
                error="file_path not found. Expected metadata.files.filepath"
            )

        logger.info(f"📁 File path: {file_path}")

        try:
            if file_path.startswith("http://") or file_path.startswith("https://"):
                 extracted_text, file_type = extract_text_from_url(file_path)
            else:
                extracted_text, file_type = extract_text_from_file(file_path)
            logger.info(request_duration.record((time.time() - start) * 1000,
             {"method": "Vision", "status": "success"}))
            logger.info(f"[✅ Vision] Extracted {len(extracted_text)} chars | type: {file_type}")

            return vision_pb2.VisionResponse(
                correlation_id=request.correlation_id,
                extracted_text=extracted_text,
                file_type=file_type,
                char_count=len(extracted_text),
                success=True
            )

        except FileNotFoundError as e:
            logger.error(f"❌ File not found: {e}")
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(str(e))
            return vision_pb2.VisionResponse(
                correlation_id=request.correlation_id,
                success=False, error=str(e)
            )

        except ValueError as e:
            logger.error(f"❌ Unsupported format: {e}")
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details(str(e))
            return vision_pb2.VisionResponse(
                correlation_id=request.correlation_id,
                success=False, error=str(e)
            )

        except Exception as e:
            logger.error(f"❌ Vision extraction failed: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return vision_pb2.VisionResponse(
                correlation_id=request.correlation_id,
                success=False, error=str(e)
            )


def serve():
    server = grpc.server(ThreadPoolExecutor(max_workers=10))
    vision_pb2_grpc.add_VisionServiceServicer_to_server(VisionService(), server)
    address = f"{GRPC_HOST}:{GRPC_PORT}"
    server.add_insecure_port(address)
    logger.info(f"🚀 Vision gRPC Server starting on {address}")
    server.start()
    logger.info("✅ Vision gRPC Server running on port 50057")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()