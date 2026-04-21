import os

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
INPUT_TOPIC = os.getenv("INPUT_TOPIC", "input.text")
OUTPUT_TOPIC = os.getenv("OUTPUT_TOPIC", "processing.text")
GUARDRAIL_HOST = os.getenv("GUARDRAIL_SERVICE_HOST", "host.docker.internal")
GUARDRAIL_PORT = int(os.getenv("GUARDRAIL_SERVICE_PORT", 50055))

HOST_DOCKER_INTERNAL="host.docker.internal"
GUARDRAIL_CLIENT_PORT=50055
