
"""
Kafka-FastAPI Gateway Service

This module implements a FastAPI-based gateway that integrates Kafka messaging,
Flink stream processing, and Guardrail validation for safe and asynchronous
event-driven processing.

Overview:
- Accepts incoming API requests and publishes them to a Kafka input topic
- Waits for processed responses from a Kafka output topic (Flink pipeline)
- Applies guardrail validation before sending events downstream
- Provides observability using OpenTelemetry (tracing + metrics)
- Ensures resilient startup with retry logic for Kafka connectivity

Key Components:
- FastAPI: Exposes REST endpoints (/send, /health)
- KafkaProducer: Sends events to INPUT_TOPIC
- KafkaConsumer: Listens for responses from OUTPUT_TOPIC
- GuardrailClient: Validates user input for safety/compliance
- ThreadPoolExecutor: Handles blocking Kafka consumer in async flow
- OpenTelemetry: Captures request latency and request count metrics

Core Flow:
1. Receive request via /send endpoint
2. Generate correlation_id (if not provided)
3. Run guardrail validation (fail-open if unavailable)
4. Publish event to Kafka INPUT_TOPIC
5. Wait for corresponding response from OUTPUT_TOPIC
6. Return response to client

Endpoints:
- POST /send:
    Sends event to Kafka after guardrail validation and returns processed result
- GET /health:
    Checks Kafka connectivity and service health

Resilience Features:
- Retry mechanism for Kafka connection during startup
- Fail-open strategy for guardrail failures
- Graceful shutdown of Kafka producer and guardrail client
- Timeout handling for Kafka response consumption

Observability:
- request_duration: Histogram for request latency (ms)
- request_counter: Counter for total requests
- Distributed tracing using OpenTelemetry

Notes:
- Designed for async workflows integrating Flink or similar stream processors
- Uses unique correlation_id to match request-response pairs
- Kafka consumer runs in a thread pool to avoid blocking async event loop
"""

import json
import uuid
import asyncio
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from kafka import KafkaProducer, KafkaConsumer, KafkaAdminClient
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import model.flink_object as flink_object
from config.constants import KAFKA_BOOTSTRAP, INPUT_TOPIC, OUTPUT_TOPIC
import logging
from fastapi import FastAPI
import sys
from pathlib import Path
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from otel import setup_otel, get_tracer,get_meter
import time
setup_otel("kafka-agent")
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


# Ensure app directory is in path
app_dir = Path(__file__).parent
if str(app_dir) not in sys.path:
    sys.path.insert(0, str(app_dir))

from clients.gaurdrail_client import GuardrailClient

executor = ThreadPoolExecutor(max_workers=10)

def make_json_serializable(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)

# ---------------- LOGGING SETUP ----------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("kafka-lifespan")

producer = None
guardrail_client = None  # Will be initialized in lifespan

logger.info(f"Resolved Kafka bootstrap = {KAFKA_BOOTSTRAP}")

# ---------------- LIFESPAN ----------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    global producer, guardrail_client

    logger.info("🚀 Application startup initiated")
    logger.info(f"Kafka bootstrap servers: {KAFKA_BOOTSTRAP}")

    max_retries = 10
    retry_delay = 5

    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"🔌 Attempt {attempt}/{max_retries} — connecting to Kafka...")

            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP,
                value_serializer=lambda v: json.dumps(
                    v, default=make_json_serializable
                ).encode("utf-8"),
                request_timeout_ms=30000,
                max_block_ms=30000,
            )

            logger.info("✅ Kafka connection established successfully")
            break

        except Exception as e:
            logger.warning(
                f"⏳ Kafka not ready (attempt {attempt}/{max_retries}) — {type(e).__name__}: {e}"
            )

            if attempt < max_retries:
                logger.info(f"⏱️ Retrying in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
            else:
                logger.error("❌ Kafka connection failed after all retry attempts")

    # Initialize guardrail client
    try:
        guardrail_client = GuardrailClient()
        logger.info("✅ Guardrail client initialized")
    except Exception as e:
        logger.warning(f"⚠️ Guardrail client initialization failed: {e}")
        guardrail_client = None

    # ---- APP RUNS HERE ----
    yield

    # ---- SHUTDOWN ----
    logger.info("🛑 Application shutdown initiated")

    if producer:
        try:
            producer.close()
            logger.info("🔒 Kafka producer closed cleanly")
        except Exception as e:
            logger.error(f"⚠️ Error while closing Kafka producer: {e}")

    if guardrail_client:
        try:
            guardrail_client.close()
            logger.info("🔒 Guardrail client closed cleanly")
        except Exception as e:
            logger.error(f"⚠️ Error while closing guardrail client: {e}")


# Create FastAPI app with lifespan
app = FastAPI(
    title="Flink Input Producer API",
    lifespan=lifespan
)


async def wait_for_response(correlation_id: str, timeout: int = 30):
    loop = asyncio.get_event_loop()

    def _consume():
        consumer = KafkaConsumer(
            OUTPUT_TOPIC,
            bootstrap_servers=KAFKA_BOOTSTRAP,
            group_id=f"api-{uuid.uuid4()}",
            auto_offset_reset="latest",
            enable_auto_commit=True,
            value_deserializer=lambda m: json.loads(m.decode("utf-8"))
        )

        try:
            waited = 0
            while waited < timeout:
                records = consumer.poll(timeout_ms=1000)
                for tp, msgs in records.items():
                    for msg in msgs:
                        value = msg.value
                        if value.get("correlation_id") == correlation_id:
                            consumer.close()
                            return value
                waited += 1
            consumer.close()
            return None
        except Exception as e:
            consumer.close()
            return {"error": str(e)}

    return await asyncio.wait_for(loop.run_in_executor(executor, _consume), timeout=timeout)


@app.post("/send")
async def send_to_kafka(event: flink_object.FlinkEvent):
    start = time.time()

    if producer is None:
        raise HTTPException(
            status_code=503,
            detail="Kafka not ready. Service is starting up."
        )

    correlation_id = event.correlation_id or str(uuid.uuid4())
    event.correlation_id = correlation_id

    # ✅ Run guardrail check if client is available
    if guardrail_client:
        try:
            guardrail_result = guardrail_client.check(
                correlation_id=correlation_id,
                user_id=event.user_id or "unknown",
                raw_query=event.raw_query or ""
            )

            if not guardrail_result.get("allowed", True):
                logger.warning(f"🚫 BLOCKED | blocked_by={guardrail_result.get('blocked_by')}")
                return {
                    "correlation_id": correlation_id,
                    "allowed": False,
                    "blocked_by": guardrail_result.get("blocked_by"),
                    "reason": guardrail_result.get("reason"),
                    "message": guardrail_result.get("message"),
                }

            logger.info(f"✅ Guardrail passed — sending to Kafka")
        except Exception as e:
            logger.error(f"❌ Guardrail check failed: {e}")
            # Fail open — don't block if guardrail check fails
            logger.info("⚠️ Proceeding without guardrail check")
    else:
        logger.warning("⚠️ Guardrail client not available")

    payload = event.model_dump() if hasattr(event, 'model_dump') else event.dict()

    logger.info(f"📤 Sending: {correlation_id}")
    logger.info(f"📦 Payload: {payload}")

    try:
        logger.info("sending to input topic")
        producer.send(INPUT_TOPIC, value=payload)
        logger.info(f"✅ Event sent to {INPUT_TOPIC}: {correlation_id}")
        producer.flush()

        response = await wait_for_response(correlation_id)
        logger.info(request_duration.record((time.time() - start) * 1000,
             {"method": "kafka", "status": "success"}))
        return response if response else {"error": "No response from Flink"}

    except Exception as e:
        import traceback
        logger.error(f"❌ Error in /send: {type(e).__name__}: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {str(e)}")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        if producer is None:
            return {
                "status": "starting",
                "kafka_connected": False,
                "kafka_bootstrap": KAFKA_BOOTSTRAP
            }

        admin = KafkaAdminClient(bootstrap_servers=KAFKA_BOOTSTRAP)
        topics = admin.list_topics()
        admin.close()
        return {
            "status": "healthy",
            "kafka_connected": True,
            "kafka_bootstrap": KAFKA_BOOTSTRAP,
            "available_topics": len(topics)
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "kafka_connected": False,
            "kafka_bootstrap": KAFKA_BOOTSTRAP,
            "error": str(e)
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7070)