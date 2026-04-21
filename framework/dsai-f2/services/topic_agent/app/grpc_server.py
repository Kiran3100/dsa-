"""
Topic Classification gRPC Service

This module implements a gRPC-based service for classifying user input text
into predefined topics using a zero-shot classification model.

Overview:
- Exposes TopicService with ClassifyTopic RPC
- Uses a zero-shot classification model to determine the most relevant topic
- Supports flexible model output formats (list or dictionary)
- Returns the primary topic along with its confidence score
- Integrates OpenTelemetry for observability (metrics + tracing)

Key Components:
- TopicService: gRPC servicer handling topic classification requests
- run_zero_shot_classification: Core inference function for topic prediction
- MODEL_CONFIG: Configuration for model behavior and candidate labels
- grpc.server: Multi-threaded server for concurrent request handling
- OpenTelemetry: Captures request latency and request count

Core Flow:
1. Receive ClassifyTopic request with correlation_id and raw_query
2. Run zero-shot classification using configured candidate labels
3. Normalize model output (supports both list and dict formats)
4. Extract labels and confidence scores
5. Select top label as primary_topic
6. Build and return TopicModelOutput response
"""



import grpc
import sys
import os
sys.path.insert(0, '/app/shared')  
from concurrent import futures
import logging
import time
from app.proto import topic_pb2
from app.proto import topic_pb2_grpc
from app.streams.inference import run_zero_shot_classification
from app.config.config import MODEL_CONFIG
from app.config.constants import LABEL, SCORE, LABELS, SCORES, PORT    
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from otel import setup_otel, get_tracer,get_meter
setup_otel("topic-agent")

# logging.basicConfig(level=logging.INFO)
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


class TopicService(topic_pb2_grpc.TopicServiceServicer):

    def ClassifyTopic(self, request, context):
        start = time.time()
        logger.info(f"Received classification request for correlation_id: {request.correlation_id}")
        
        try:
            result = run_zero_shot_classification(
                request.raw_query,
                MODEL_CONFIG,
                "candidate_labels"
            )

            if isinstance(result, list):
                labels = [r[LABEL] for r in result]
                scores = [r[SCORE] for r in result]
            else:
                labels = result.get(LABELS, [])
                scores = result.get(SCORES, [])
            logger.info("after calling") 
            response = topic_pb2.TopicModelOutput(
                correlation_id=request.correlation_id,
                primary_topic=labels[0] if labels else "",
                confidence_score=float(scores[0]) if scores else 0.0,
            )      
            duration_ms = (time.time() - start) * 1000
            request_duration.record(duration_ms, {"method": "ClassifyTopic", "status": "success"})
            logger.info(f"✅ ClassifyTopic | duration={duration_ms:.2f}ms")
            logger.info(f"Classification successful: {response.primary_topic}")
            return response
            
        except Exception as e:
            logger.error(f"Classification failed: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Classification error: {str(e)}")
            duration_ms = (time.time() - start) * 1000

            # ✅ Record failed duration too
            request_duration.record(duration_ms, {"method": "ClassifyTopic", "status": "error"})
            request_counter.add(1, {"method": "ClassifyTopic", "status": "error"})
            logger.error(f"❌ ClassifyTopic failed | duration={duration_ms:.2f}ms | error={e}")
            return topic_pb2.TopicModelOutput()

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    topic_pb2_grpc.add_TopicServiceServicer_to_server(
        TopicService(), server
    )
    server.add_insecure_port(PORT)
    logger.info("🚀 Topic gRPC Server starting on port 50052")
    server.start()
    logger.info("✅ Topic gRPC Server running")
    server.wait_for_termination()

if __name__ == "__main__":
    serve()