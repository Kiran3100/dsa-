"""
Named Entity Recognition (NER) gRPC Service

This module implements an asynchronous gRPC service for extracting named
entities from user-provided text using an NLP-based inference model.

Overview:
- Exposes NERService with ExtractEntities RPC
- Processes raw text input to identify structured entities
- Filters entities based on configured expected types
- Returns extracted entities along with metadata
- Integrates OpenTelemetry for observability (metrics + tracing)

Key Components:
- NERService: gRPC servicer handling entity extraction requests
- run_ner_inference: Core NLP inference function for entity detection
- NER_MODEL_CONFIG: Configuration defining expected entity types
- grpc.aio.server: Async server for scalable request handling
- OpenTelemetry: Tracks request latency and request count

Core Flow:
1. Receive ExtractEntities request with correlation_id and raw_query
2. Run NER inference on input text
3. Filter entities based on expected types from configuration
4. Normalize and structure entity outputs
5. Build protobuf response with extracted entities and metadata
6. Return response to client
"""

import grpc
from concurrent import futures
import logging
import time

from app.proto import ner_pb2
from app.proto import ner_pb2_grpc
from app.streams.inference import run_ner_inference
from app.config.config import NER_MODEL_CONFIG
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from otel import setup_otel, get_tracer,get_meter
from app.config.config import NER_CLIENT_PORT
setup_otel("ner-agent")
logging.basicConfig(level=logging.INFO)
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

class NERService(ner_pb2_grpc.NERServiceServicer):

    async def ExtractEntities(self, request, context):
        start = time.time()
        logger.info(f"[➡️ NER] Received request for ID: {request.correlation_id}")

        try:
            raw_ner_data = await run_ner_inference(request.raw_query)
            logger.debug(f"[DEBUG] Raw NER output: {raw_ner_data}")

            extracted_entities = []
            expected = {x.upper() for x in NER_MODEL_CONFIG.expected_entity_types}

            for entity_type, word_list in raw_ner_data.items():
                etype = entity_type.upper()

                if etype not in expected:
                    continue

                for word in word_list:
                    if word and isinstance(word, str):
                        extracted_entities.append(
                            ner_pb2.EntityDetail(
                                entity_type=etype,
                                word=word.strip(),
                                score=1.0
                            )
                        )
            logger.info(request_duration.record((time.time() - start) * 1000,
             {"method": "NER", "status": "success"}))
            logger.info(f"[✅ NER] Extracted {len(extracted_entities)} entities for ID: {request.correlation_id}")

            response = ner_pb2.EntityOutput(
                correlation_id=request.correlation_id,
                extracted_entities=extracted_entities,
            )
            # ✅ map<string, float> must be set after construction
            response.metadata["entity_count"] = float(len(extracted_entities))

            return response

        except Exception as e:
            logger.error(f"❌ NER extraction failed: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"NER error: {str(e)}")
            return ner_pb2.EntityOutput()


def serve():
    server = grpc.aio.server()
    ner_pb2_grpc.add_NERServiceServicer_to_server(NERService(), server)
    server.add_insecure_port(NER_CLIENT_PORT)
    logger.info("🚀 NER gRPC Server starting on port 50054")
    return server


async def main():
    server = serve()
    await server.start()
    logger.info("✅ NER gRPC Server running on port 50054")
    await server.wait_for_termination()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())