"""
Router Service
- Consumes enriched events from processing.text
- Routes to RAG/API/Custom agents based on topic
- Produces final response to output.text
"""
import os
import sys
import json
import asyncio
import aiohttp
import logging
from kafka import KafkaConsumer, KafkaProducer
from fastapi import FastAPI
import time
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from otel import setup_otel, get_tracer,get_meter
setup_otel("router-agent")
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

from config.constants import KAFKA_BOOTSTRAP,PROCESSING_TOPIC,OUTPUT_TOPIC,RAG_URL,API_URL,CUSTOM_URL,ROUTING_MAP

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - Router - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

AGENT_URLS = {
    "rag":    RAG_URL,
    "api":    API_URL,
    "custom": CUSTOM_URL
}

# ============ KAFKA SETUP ============
producer = KafkaProducer(
    bootstrap_servers=KAFKA_BOOTSTRAP,
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    acks='all'
)
logger.info(f"✅ Kafka Producer connected to {KAFKA_BOOTSTRAP}")


# ============ ROUTER LOGIC ============
class OrchestrationRouter:
    """
  OrchestrationRouter is a dynamic routing and orchestration layer responsible for
    directing incoming requests to appropriate downstream agents based on topic classification.

    Responsibilities:
    - Loads routing and agent configurations from a YAML file
    - Extracts topic labels from incoming request metadata
    - Maps extracted labels to corresponding agent routes
    - Executes multiple agent calls asynchronously in parallel
    - Aggregates, normalizes, and merges responses from different agents
    - Handles failures gracefully and provides structured error reporting

    Key Features:
    - Config-driven routing (no hardcoding of agent logic)
    - Dynamic label-to-agent mapping for flexible extensibility
    - Parallel execution using asyncio.gather for improved performance
    - Standardized response structure across heterogeneous agents
    - Fallback mechanisms when no labels or routes are found (default → "rag")
    - Robust error handling for HTTP and unexpected failures

    Workflow:
    1. Extract topic labels from request metadata (primary + candidate labels)
    2. Map labels to agent routes using configuration
    3. Prepare a unified payload for all target agents
    4. Execute agent calls concurrently using aiohttp
    5. Collect and normalize individual agent responses
    6. Merge outputs into a single aggregated response
    7. Return final structured response with metadata and errors (if any)

    Methods:
    - _extract_labels(metadata): Extracts topic labels from request metadata
    - _detect_routes(labels): Maps labels to configured agent routes
    - _call_agent(session, agent_name, payload): Calls a single agent endpoint
    - process_message_async_orchestration(request): Main orchestration entry point

    Input Format:
    - correlation_id: Unique identifier for request tracking
    - raw_query: User query text
    - metadata.agents.topic_model:
        - primary_topic: Main predicted topic
        - candidate_labels: Alternative topic labels

    Output Format:
    - correlation_id: Request identifier
    - raw_query: Original query
    - metadata:
        - final_answer: Combined response from all successful agents
        - agents_called: List of invoked agents
        - agents_successful: Successfully completed agents
        - data: Individual agent responses
        - errors: List of failed agent errors (if any)
        - original_labels: Extracted topic labels

    Notes:
    - Designed for scalable microservices and multi-agent architectures
    - Easily extensible by updating YAML configuration (no code changes required)
    - Uses aiohttp for async HTTP communication with downstream services
    - Critical to use asyncio.gather for parallel execution (not session.gather)
    """
    def __init__(self):
        self.routing_map = ROUTING_MAP
        self.agent_urls  = AGENT_URLS
        logger.info(f"🔧 Router initialized with {len(self.routing_map)} rules")

    def extract_topic(self, metadata: dict) -> str:
        """Extract primary topic from enriched metadata — agents.topic.primary_topic"""
        agents = metadata.get("agents", {})

        # ✅ Fixed: use "topic" not "topic_model"
        topic_data = agents.get("topic", {})
        primary    = topic_data.get("primary_topic", "").lower().strip()

        logger.info(f"📌 Primary topic: '{primary}'")
        return primary

    def get_target_agents(self, topic: str) -> list:
        agents = self.routing_map.get(topic, ["rag"])
        logger.info(f"🎯 Topic '{topic}' → Agents: {agents}")
        return agents

    async def call_agent(
        self,
        session: aiohttp.ClientSession,
        agent_name: str,
        payload: dict
    ) -> dict:
        url = self.agent_urls.get(agent_name)

        if not url:
            logger.error(f"❌ No URL configured for agent: {agent_name}")
            return {"status": "failed", "agent": agent_name, "error": "No endpoint configured"}

        logger.info(f"🔄 Calling {agent_name} at {url}")

        try:
            async with session.post(url, json=payload, timeout=30) as resp:
                resp.raise_for_status()
                data = await resp.json()
                logger.info(f"✅ {agent_name}: Success")
                return {"status": "success", "agent": agent_name, "result": data.get("result", data)}

        except Exception as e:
            logger.error(f"❌ {agent_name}: Error - {e}")
            return {"status": "failed", "agent": agent_name, "error": str(e)}

    async def route_event(self, event: dict) -> dict:
        start = time.time()

        logger.info("="*70)
        logger.info("🔀 ROUTER PROCESSING START")
        logger.info("="*70)

        correlation_id = event.get("correlation_id")
        user_id        = event.get("user_id")
        raw_query      = event.get("raw_query", "")
        user_roles     = event.get("user_roles", [])
        metadata       = event.get("metadata", {})

        logger.info(f"📨 Correlation ID: {correlation_id}")
        logger.info(f"📝 Query: {raw_query[:100]}")

        # ============ ROUTING ============
        topic         = self.extract_topic(metadata)
        target_agents = self.get_target_agents(topic)

        # ============ CALL AGENTS ============
        agent_payload = {
            "correlation_id": correlation_id,
            "user_id":        user_id,
            "raw_query":      raw_query,
            "metadata":       metadata
        }

        async with aiohttp.ClientSession() as session:
            tasks   = [self.call_agent(session, agent, agent_payload) for agent in target_agents]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        # ============ MERGE RESULTS ============
        final_results = {}
        errors        = []

        for i, agent_name in enumerate(target_agents):
            result = results[i]
            if isinstance(result, Exception):
                logger.error(f"⚠️ Exception for {agent_name}: {result}")
                errors.append({"agent": agent_name, "error": str(result)})
            elif result.get("status") == "success":
                final_results[agent_name] = result.get("result")
            else:
                errors.append({"agent": agent_name, "error": result.get("error")})

        # ============ BUILD RESPONSE ============
        # ✅ Preserve full original metadata structure
        # ✅ Update agents section with routing results
        updated_metadata = {
            **metadata,                         # preserves user_info, auth, files, anomaly_features etc.
            "agents": {
                **metadata.get("agents", {}),   # preserves topic, sentiment, ner, vision, anomaly
                "routing": {
                    "topic":              topic,
                    "agents_called":      target_agents,
                    "agents_successful":  list(final_results.keys()),
                    "failed":             [e["agent"] for e in errors] if errors else [],
                    "answer":             {
                        agent: res.get("text", res)
                        for agent, res in final_results.items()
                    },
                    "errors":             errors if errors else None
                }
            }
        }

        response = {
            "correlation_id": correlation_id,
            "user_id":        user_id,
            "raw_query":      raw_query,
            "user_roles":     user_roles,
            "metadata":       updated_metadata
        }
        logger.info(request_duration.record((time.time() - start) * 1000,
             {"method": "router", "status": "success"}))
        logger.info("✅ ROUTER PROCESSING COMPLETE")
        logger.info(f"🎯 Agents called: {target_agents}")
        logger.info(f"📊 Successful: {len(final_results)}/{len(target_agents)}")
        logger.info("="*70)

        return response


# ============ KAFKA CONSUMER LOOP ============
router = OrchestrationRouter()

async def consume_and_route():
    consumer = KafkaConsumer(
        PROCESSING_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP,
        group_id="router-service",
        auto_offset_reset="latest",
        enable_auto_commit=True,
        value_deserializer=lambda m: json.loads(m.decode("utf-8"))
    )

    logger.info(f"🔄 Router consuming from: {PROCESSING_TOPIC}")
    logger.info(f"📤 Router producing to:   {OUTPUT_TOPIC}")

    try:
        for message in consumer:
            event = message.value
            try:
                response = await router.route_event(event)
                producer.send(OUTPUT_TOPIC, value=response)
                producer.flush()
                logger.info(f"✅ Response sent: {response.get('correlation_id')}")

            except Exception as e:
                logger.error(f"❌ Routing error: {e}")
                producer.send(OUTPUT_TOPIC, value={
                    "correlation_id": event.get("correlation_id", "unknown"),
                    "error": str(e),
                    "stage": "router"
                })
                producer.flush()

    finally:
        consumer.close()
        logger.info("🛑 Router consumer stopped")


# ============ FASTAPI ============
app = FastAPI(title="Router Service")

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "router"}


# ============ ENTRY POINT ============
if __name__ == "__main__":
    try:
        asyncio.run(consume_and_route())
    except KeyboardInterrupt:
        logger.info("🛑 Router stopped by user")
    except Exception as e:
        logger.error(f"❌ Router failed: {e}")
        raise