"""
Flink Enrichment Pipeline

Overview:
This module implements a real-time data processing pipeline using PyFlink that
consumes events from Kafka, enriches them using multiple AI/ML gRPC services,
and publishes the enriched output back to Kafka.

Core Responsibilities:
- Consume raw events from Kafka input topic
- Perform multi-agent enrichment using:
    - Vision (OCR / file text extraction)
    - Topic Classification
    - Sentiment Analysis
    - Named Entity Recognition (NER)
    - Anomaly Detection (conditional)
- Execute gRPC calls asynchronously and in parallel
- Merge responses into a unified enriched event structure
- Produce enriched events to Kafka output topic

Architecture:
- Kafka → Flink → gRPC Agents → Kafka
- Uses async gRPC (grpc.aio) for non-blocking service calls
- Channel pooling ensures efficient connection reuse
- Parallel execution handled via asyncio.gather

Key Components:
1. call_grpc_agent:
   Generic async wrapper for invoking gRPC clients with timeout and error handling

2. enrich_event_async:
   Core enrichment logic:
   - Parses input message
   - Calls Vision first (if file present) to enhance query
   - Executes Topic, Sentiment, NER in parallel
   - Optionally calls Anomaly service
   - Merges all results into structured metadata

3. EnrichmentMapper:
   Custom PyFlink MapFunction:
   - Initializes async event loop per task slot
   - Creates and manages gRPC clients
   - Executes async enrichment inside Flink map operation

4. run_flink_job:
   - Configures Kafka source and sink
   - Builds the Flink streaming pipeline
   - Connects source → enrichment → sink

"""
import json
import asyncio
import logging
from config.constants import TOPIC_SERVICE_HOST, TOPIC_SERVICE_PORT, SENTIMENT_SERVICE_HOST, SENTIMENT_SERVICE_PORT
from config.constants import NER_SERVICE_HOST, NER_SERVICE_PORT,KAFKA_BOOTSTRAP, INPUT_TOPIC,PROCESSING_TOPIC
from config.constants import VISION_SERVICE_HOST, VISION_SERVICE_PORT, ANOMALY_SERVICE_HOST,ANOMALY_SERVICE_PORT
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from otel import setup_otel, get_tracer,get_meter
setup_otel("flink-agent")
logger = logging.getLogger(__name__)

tracer = get_tracer(__name__)
meter  = get_meter(__name__) 

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

app_dir = os.path.join(current_dir, 'app')
if os.path.exists(app_dir) and app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from pyflink.datastream import StreamExecutionEnvironment
from pyflink.datastream.connectors.kafka import (
    KafkaSource, KafkaOffsetsInitializer,
    KafkaSink, KafkaRecordSerializationSchema
)
from pyflink.common.serialization import SimpleStringSchema
from pyflink.common.watermark_strategy import WatermarkStrategy
from pyflink.common.typeinfo import Types
from pyflink.datastream.functions import MapFunction, RuntimeContext

logger = logging.getLogger(__name__)


# ============ GENERIC ASYNC gRPC CALLER ============
async def call_grpc_agent(client_fn, payload, name, timeout: float = 30.0):
    """
    Generic async gRPC caller — same pattern as the old HTTP call_agent.
    Uses grpc.aio so no run_in_executor needed.
    """
    logger.info(f"[➡️  {name}] gRPC call start")
    try:
        result = await asyncio.wait_for(client_fn(payload), timeout=timeout)
        logger.info(f"[✅ {name}] gRPC call completed")
        return (name, result)
    except asyncio.TimeoutError:
        logger.error(f"[❌ {name}] gRPC call timed out after {timeout}s")
        return (name, {"error": f"{name} timed out"})
    except Exception as e:
        logger.error(f"[❌ {name}] gRPC call failed: {e}")
        return (name, {"error": str(e)})


# ============ MAIN PROCESSOR ============
async def enrich_event_async(
    raw_msg: str,
    topic_client,
    sentiment_client,
    ner_client,
    vision_client,
    anomaly_client
) -> str:
    logger.info("=" * 70)
    logger.info("🚀 FLINK PROCESSING START")
    logger.info("=" * 70)

    if not raw_msg or not raw_msg.strip():
        logger.error("❌ Received empty message from Kafka")
        return json.dumps({
            "correlation_id": "unknown",
            "error": "Empty message received",
            "stage": "flink_enrichment"
        })

    logger.info(f"📦 Raw message: {raw_msg[:200]}")

    try:
        msg = json.loads(raw_msg)
        logger.info(f"📨 Correlation ID: {msg.get('correlation_id')}")
        logger.info(f"📝 Query: {msg.get('raw_query', '')[:100]}")

        correlation_id = msg.get("correlation_id")
        user_id        = msg.get("user_id")
        raw_query      = msg.get("raw_query", "")
        metadata       = msg.get("metadata", {})

        # Handle metadata if it came as a string (double-encoded JSON)
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except Exception:
                metadata = {}

        agent_payload = {
            "correlation_id": correlation_id,
            "user_id":        user_id,
            "raw_query":      raw_query,
            "user_roles":     msg.get("user_roles", []),
            "label_type":     msg.get("label_type", ""),
            "metadata":       metadata
        }

        anomaly_features=  metadata.get("anomaly_features", [])
 # ✅ Add anomaly only if features present
        if anomaly_features:
            logger.info(f"🚨 anomaly_features detected ({len(anomaly_features)}) — adding anomaly task")
            anomaly_payload = {
                **agent_payload,
                "metadata": {**metadata, "anomaly_features": anomaly_features}
            }
            anomaly_result = await call_grpc_agent(
                anomaly_client.detect, anomaly_payload, "anomaly", timeout=30.0
            )
        else:
            logger.info("ℹ️  No anomaly_features in metadata — skipping Anomaly Agent")
        # ============ VISION SERVICE (runs first — updates raw_query) ============
        extracted_text = None
        vision_result  = None

        file_path = (metadata.get("files", {}).get("filePath") or
                     metadata.get("files", {}).get("filepath"))

        if file_path:
            logger.info(f"🖼️  File path detected: {file_path}")
            vision_payload = {
                **agent_payload,
                "metadata": {**metadata, "files": {"filePath": file_path}}
            }
            vision_result = await call_grpc_agent(
                vision_client.extract, vision_payload, "vision", timeout=60.0
            )

            if vision_result.get("success") and vision_result.get("extracted_text"):
                extracted_text = vision_result["extracted_text"]
                logger.info(f"📄 Extracted text ({len(extracted_text)} chars)")
                raw_query = f"{raw_query}\n\nExtracted Content:\n{extracted_text}"
                agent_payload["raw_query"] = raw_query
                vision_result = ("vision", vision_result)
            else:
                logger.error(f"❌ Vision error: {vision_result.get('error')}")
                vision_result = ("vision", vision_result)
        else:
            logger.info("ℹ️  No file_path in metadata.files — skipping vision service")

        # ============ PARALLEL gRPC CALLS ============
        logger.info(f"anomaly_features: {anomaly_features}")

        # ✅ Always run topic, sentiment, NER
        tasks = [
            call_grpc_agent(topic_client.classify,    agent_payload, "topic"),
            call_grpc_agent(sentiment_client.analyze, agent_payload, "sentiment"),
            call_grpc_agent(ner_client.extract,       agent_payload, "ner"),
        ]
       
        # ✅ Fire all in parallel
        parallel_results  = await asyncio.gather(*tasks, return_exceptions=True)

        # ============ MERGE RESULTS ============
        enriched_metadata = metadata.copy()
        enriched_metadata["agents"] = {}
        anomaly_result = None        # 👈 ADD THIS LINE

         # Add anomaly result if it exists
        if anomaly_result and not isinstance(anomaly_result, Exception):
            name, data = anomaly_result
            enriched_metadata["agents"][name] = data
            logger.info(f"✅ Merged anomaly results")

        # Add vision result if it exists
        if vision_result and not isinstance(vision_result, Exception):
            name, data = vision_result
            enriched_metadata["agents"][name] = data
            logger.info(f"✅ Merged vision results")
            
        for result in parallel_results:
            if isinstance(result, Exception):
                logger.error(f"⚠️ Agent exception: {result}")
                continue
            name, data = result
            enriched_metadata["agents"][name] = data
            logger.info(f"✅ Merged {name} results")

        if extracted_text:
            enriched_metadata["extracted_text"]  = extracted_text
            enriched_metadata["has_file_content"] = True

        # ============ BUILD ENRICHED EVENT ============
        enriched_event = {
            "correlation_id": correlation_id,
            "user_id":        user_id,
            "raw_query":      raw_query,
            "user_roles":     msg.get("user_roles", []),
            "metadata":       enriched_metadata
        }

        if file_path:
            enriched_event["file_path"] = file_path

        logger.info("✅ FLINK PROCESSING COMPLETE")
        logger.info(f"📊 Agents called: {list(enriched_metadata['agents'].keys())}")
        if extracted_text:
            logger.info(f"📄 Extracted text length: {len(extracted_text)} chars")
        logger.info("=" * 70)

        return json.dumps(enriched_event)

    except json.JSONDecodeError as e:
        logger.error(f"❌ JSON Parse Error: {e}")
        return json.dumps({
            "correlation_id": "unknown",
            "error":          f"Invalid JSON: {str(e)}",
            "stage":          "flink_enrichment",
            "raw_message":    raw_msg[:200]
        })

    except Exception as e:
        logger.error(f"❌ FATAL ERROR in Flink processing: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return json.dumps({
            "correlation_id": "unknown",
            "error":          str(e),
            "stage":          "flink_enrichment"
        })


# ============ FLINK MAP FUNCTION ============
from pyflink.datastream.functions import MapFunction, RuntimeContext


class EnrichmentMapper(MapFunction):

    def __init__(
        self,
        topic_host: str,    topic_port: int,
        sentiment_host: str, sentiment_port: int,
        ner_host: str,       ner_port: int,
        vision_host: str,    vision_port: int,
        anomaly_host: str,   anomaly_port: int
    ):
        self.topic_host      = topic_host
        self.topic_port      = topic_port
        self.sentiment_host  = sentiment_host
        self.sentiment_port  = sentiment_port
        self.ner_host        = ner_host
        self.ner_port        = ner_port
        self.vision_host     = vision_host
        self.vision_port     = vision_port
        self.anomaly_host    = anomaly_host
        self.anomaly_port    = anomaly_port

        # ✅ clients are None until open() — never serialize live gRPC channels
        self.topic_client     = None
        self.sentiment_client = None
        self.ner_client       = None
        self.vision_client    = None
        self.anomaly_client   = None
        self._loop            = None

    def open(self, runtime_context: RuntimeContext):
        """
        Called once per task slot after deserialization.
        Creates event loop and connects all gRPC clients via channel pool.
        """
        from clients.topic_client     import TopicClient
        from clients.sentiment_client import SentimentClient
        from clients.ner_client       import NERClient
        from clients.vision_client    import VisionClient
        from clients.anomaly_client   import AnomalyClient

        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)

        self.topic_client     = TopicClient(host=self.topic_host,     port=self.topic_port)
        self.sentiment_client = SentimentClient(host=self.sentiment_host, port=self.sentiment_port)
        self.ner_client       = NERClient(host=self.ner_host,         port=self.ner_port)
        self.vision_client    = VisionClient(host=self.vision_host,   port=self.vision_port)
        self.anomaly_client   = AnomalyClient(host=self.anomaly_host, port=self.anomaly_port)

        # ✅ Connect all clients using channel pool
        self._loop.run_until_complete(asyncio.gather(
            self.topic_client._connect(),
            self.sentiment_client._connect(),
            self.ner_client._connect(),
            self.vision_client._connect(),
            self.anomaly_client._connect(),
        ))

        logger.info("✅ All gRPC clients connected via channel pool")

    def close(self):
        """Close all channels via pool on shutdown."""
        if self._loop:
            from clients.channel_pool import channel_pool
            try:
                self._loop.run_until_complete(channel_pool.close_all())
                logger.info("🔒 All gRPC channels closed")
            except Exception as e:
                logger.warning(f"⚠️ Error closing channels: {e}")

    def map(self, value: str) -> str:
        return self._loop.run_until_complete(
            enrich_event_async(
                value,
                self.topic_client,
                self.sentiment_client,
                self.ner_client,
                self.vision_client,
                self.anomaly_client
            )
        )

# ============ FLINK JOB DEFINITION ============
def run_flink_job():
    """Main Flink job - connects Kafka source to sink with enrichment"""

    logger.info("🚀 Initializing Flink Job...")

    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(1)
    env.enable_checkpointing(60000)

    # ============ KAFKA SOURCE ============
    source = (
        KafkaSource.builder()
        .set_bootstrap_servers(KAFKA_BOOTSTRAP)
        .set_topics(INPUT_TOPIC)
        .set_group_id("flink-async-router")
        .set_value_only_deserializer(SimpleStringSchema())
        .set_starting_offsets(KafkaOffsetsInitializer.earliest())
        .build()
    )
    logger.info(f"📥 Kafka Source: {INPUT_TOPIC}")

    # ============ KAFKA SINK ============
    sink = (
        KafkaSink.builder()
        .set_bootstrap_servers(KAFKA_BOOTSTRAP)
        .set_record_serializer(
            KafkaRecordSerializationSchema.builder()
            .set_topic(PROCESSING_TOPIC)
            .set_value_serialization_schema(SimpleStringSchema())
            .build()
        )
        .build()
    )
    logger.info(f"📤 Kafka Sink: {PROCESSING_TOPIC}")

    # ============ PROCESSING PIPELINE ============
    ds = env.from_source(
        source,
        WatermarkStrategy.no_watermarks(),
        "Kafka Input Source"
    )

    # ✅ Use MapFunction class instead of bare function
    # Passes only serializable host/port — gRPC client created in open()
    enriched = ds.map(
        EnrichmentMapper(
            topic_host=TOPIC_SERVICE_HOST,
            topic_port=TOPIC_SERVICE_PORT,
            sentiment_host=SENTIMENT_SERVICE_HOST,
            sentiment_port=SENTIMENT_SERVICE_PORT,
            ner_host =NER_SERVICE_HOST,
            ner_port=NER_SERVICE_PORT,
            vision_host=VISION_SERVICE_HOST,
            vision_port=VISION_SERVICE_PORT,
            anomaly_host=ANOMALY_SERVICE_HOST,
            anomaly_port=ANOMALY_SERVICE_PORT

        ),
        output_type=Types.STRING()
    )

    enriched.sink_to(sink)

    logger.info("▶️  Starting Flink Job Execution...")
    logger.info(f"🔗 Pipeline: {INPUT_TOPIC} → Enrichment → {PROCESSING_TOPIC}")
    env.execute("Flink Enrichment Job")
    logger.info("✅ Flink job completed")


# ============ ENTRY POINT ============
if __name__ == "__main__":
    try:
        run_flink_job()
    except KeyboardInterrupt:
        logger.info("🛑 Flink job stopped by user")
    except Exception as e:
        logger.error(f"❌ Flink job failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)