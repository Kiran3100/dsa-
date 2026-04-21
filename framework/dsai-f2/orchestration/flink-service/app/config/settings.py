
import os
from pyflink.datastream import OutputTag
from pyflink.common.typeinfo import Types

import aiohttp

# External service URLs (can be overridden via env)
TOPIC_MODEL_URL = os.environ.get("TOPIC_MODEL_URL", "http://127.0.0.1:8007/classify_topic?label_type=candidate_labels")
SENTIMENT_URL = os.environ.get("SENTIMENT_URL", "http://127.0.0.1:8005/analyze_sentiment")
NER_URL = os.environ.get("NER_URL", "http://127.0.0.1:8003/extract_entities")
VISION_URL = os.environ.get("VISION_URL", "http://vision-analysis-service:8005/analyze_image")



HTTP_TIMEOUT = float(os.environ.get("HTTP_TIMEOUT", 5.0))

# Output tags for side outputs (use PICKLE to pass Python objects)
RAG_TAG = OutputTag("rag-command", Types.STRING())
PREDICT_TAG = OutputTag("predict-command", Types.STRING())
ACTION_TAG = OutputTag("action-command", Types.STRING())
# REPLY_TAG = OutputTag("final-reply", Types.STRING())

# Kafka connection details
KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

# Topics
KAFKA_INPUT_TOPIC = os.environ.get("KAFKA_INPUT_TOPIC", "request.incoming")
KAFKA_RAG_TOPIC = "request.internal.rag"
KAFKA_PREDICT_TOPIC = "request.internal.predict"
KAFKA_ACTION_TOPIC = "request.internal.action"
# KAFKA_REPLY_TOPIC = "response.agent.reply"


# Serialization helpers (JSON)
import json
def serialize_json(value: dict) -> str:
    return json.dumps(value)

def deserialize_json(value: bytes):
    return json.loads(value.decode("utf-8"))


async def call_rag_agent(command: dict):
    """Call the RAG agent service."""
    url = "http://localhost:8001/rag"
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=command) as response:
            return await response.json()


async def call_api_agent(command: dict):
    """Call the API Integration agent service."""
    url = "http://localhost:8002/api"
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=command) as response:
            return await response.json()


async def call_prediction_agent(command: dict):
    """Call the ML Prediction agent service."""
    url = "http://localhost:8003/predict"
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=command) as response:
            return await response.json()
