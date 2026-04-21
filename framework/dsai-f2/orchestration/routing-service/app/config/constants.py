import os
import yaml

# ── Routing Map ──────────────────────────────────────────────────────────────
_ROUTING_MAP_PATH = os.path.join(os.path.dirname(__file__), "routing_config.yaml")

with open(_ROUTING_MAP_PATH, "r") as f:
    _routing_config = yaml.safe_load(f)

ROUTING_MAP: dict[str, list[str]] = _routing_config.get("routing_map", {})
# ============ CONFIGURATION ============
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
PROCESSING_TOPIC = os.getenv("PROCESSING_TOPIC", "processing.text")
OUTPUT_TOPIC = os.getenv("OUTPUT_TOPIC", "output.text")

# Agent endpoints
RAG_URL    = os.getenv("RAG_URL",    "http://host.docker.internal:9091/rag")
API_URL    = os.getenv("API_URL",    "http://host.docker.internal:9091/api")
CUSTOM_URL = os.getenv("CUSTOM_URL", "http://host.docker.internal:9091/custom")