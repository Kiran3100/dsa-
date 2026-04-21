"""
Sentiment Analysis gRPC Service

This module implements an asynchronous gRPC service for analyzing the sentiment
of user-provided text using an LLM or NLP-based classification model.

Overview:
- Exposes SentimentService with AnalyzeSentiment RPC
- Processes raw text input to classify sentiment (e.g., POSITIVE, NEGATIVE, NEUTRAL)
- Selects the dominant sentiment based on confidence scores
- Returns overall sentiment along with confidence score
- Integrates OpenTelemetry for observability (metrics + tracing)

Key Components:
- SentimentService: gRPC servicer handling sentiment analysis requests
- run_sentiment_classification: Core async inference function for classification
- LLM_RESOLVED_CONFIG: Provides allowed sentiment labels
- grpc.aio.server: Async server for high-concurrency processing
- OpenTelemetry: Tracks request latency and request count

Core Flow:
1. Receive AnalyzeSentiment request with correlation_id and raw_query
2. Run sentiment classification model on input text
3. Normalize model output into label-score mapping
4. Identify highest confidence sentiment (primary_sentiment)
5. Validate sentiment against configured labels
6. Build and return SentimentOutput response
"""


import grpc
from concurrent import futures
import logging
import time

from app.proto import sentiment_pb2
from app.proto import sentiment_pb2_grpc
from app.streams.inference import run_sentiment_classification
from app.config.llm_loader import LLM_RESOLVED_CONFIG
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from otel import setup_otel, get_tracer,get_meter
from app.config.config import SENTIMENT_CLIENT_PORT
setup_otel("sentiment-agent")
tracer = get_tracer(__name__)
labels = LLM_RESOLVED_CONFIG["labels"]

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


class SentimentService(sentiment_pb2_grpc.SentimentServiceServicer):

    async def AnalyzeSentiment(self, request, context):
        start = time.time()
        logger.info(f"[➡️ Sentiment] Received request with Correlation ID: {request.correlation_id}")

        try:
            classification_result = await run_sentiment_classification(request.raw_query)

            if isinstance(classification_result, list) and isinstance(classification_result[0], list):
                classification_result = classification_result[0]

            if not isinstance(classification_result, list) or not classification_result:
                context.set_code(grpc.StatusCode.INTERNAL)
                context.set_details("Invalid or empty response from sentiment model.")
                return sentiment_pb2.SentimentOutput()

            try:
                all_scores_dict = {item["label"].upper(): item["score"] for item in classification_result}
            except (KeyError, TypeError):
                context.set_code(grpc.StatusCode.INTERNAL)
                context.set_details("Unexpected response format from sentiment model.")
                return sentiment_pb2.SentimentOutput()

            primary_sentiment, confidence_score = max(all_scores_dict.items(), key=lambda x: x[1])

            if primary_sentiment not in labels:
                primary_sentiment = "NEUTRAL"
            duration_ms = (time.time() - start) * 1000
            request_duration.record(duration_ms, {"sentiment": primary_sentiment})

            logger.info(f"[✅ Sentiment] Classified as {primary_sentiment} "
                       f"with confidence {confidence_score:.4f} for ID: {request.correlation_id}")

            return sentiment_pb2.SentimentOutput(
                correlation_id=request.correlation_id,
                overall_sentiment=primary_sentiment,
                confidence_score=float(confidence_score)
            )

        except Exception as e:
            logger.error(f"❌ Sentiment classification failed: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Classification error: {str(e)}")
            return sentiment_pb2.SentimentOutput()


def serve():
    # ✅ Use AsyncioExecutor since run_sentiment_classification is async
    server = grpc.aio.server()
    sentiment_pb2_grpc.add_SentimentServiceServicer_to_server(SentimentService(), server)
    server.add_insecure_port(SENTIMENT_CLIENT_PORT)
    logger.info("🚀 Sentiment gRPC Server starting on port 50053")
    return server


async def main():
    server = serve()
    await server.start()
    logger.info("✅ Sentiment gRPC Server running")
    await server.wait_for_termination()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())