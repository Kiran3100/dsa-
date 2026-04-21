# DSAI Fusion — Setup Guide

## Prerequisites

- Git
- Python 3.10
- Docker Desktop (for Docker setup)
- Kafka (for local setup only)

---

## Getting the Code

```bash
git clone https://github.com/digitalsprint/dsai-fusion
cd dsai-fusion
git checkout work
```

---

# 🖥️ LOCAL SETUP

## Step 1 — Python Virtual Environment

Make sure Python 3.10 is installed.

```bash
py -3.10 -m venv .venv
```

---

## Step 2 — Flink Setup

- Download **Flink 2.0**
- Place the following JARs inside the `flink/lib` folder:
  - `flink-sql-connector-kafka`
  - `flink-python`

---

## Step 3 — Run Topic Agent

```bash
cd D:\dsai-fusion\services\topic_agent

py -3.10 -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt

uvicorn app.main:app --reload --port 8008
```

Swagger UI → http://127.0.0.1:8008/docs

---

## Step 4 — Run NER Agent

```bash
cd D:\dsai-fusion\services\ner_agent

py -3.10 -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt

uvicorn app.main:app --reload --port 8010
```

Swagger UI → http://127.0.0.1:8010/docs

---

## Step 5 — Run Kafka

Make sure Kafka is downloaded and installed on your system.

```bash
# Navigate to your Kafka installation folder and open cmd

# 1. Generate a cluster ID
bin\windows\kafka-storage.bat random-uuid

# 2. Format storage with the generated ID (replace <cluster-id> with the output above)
bin\windows\kafka-storage.bat format -t <cluster-id> -c config\kraft\server.properties

# 3. Start Kafka server
bin\windows\kafka-server-start.bat config\kraft\server.properties

# 4. Open a new cmd in the same Kafka folder and create topics
bin\windows\kafka-topics.bat --create --topic output.text --bootstrap-server localhost:9092
bin\windows\kafka-topics.bat --create --topic input.text  --bootstrap-server localhost:9092
```

---

## Step 6 — Run API Gateway (Kafka Producer)

```bash
cd D:\dsai-fusion\infrastructure\message_broker\oe

py -3.10 -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt

uvicorn app.main:app --reload --port 7071
```

Swagger UI → http://127.0.0.1:7071/docs

---

## Step 7 — Run Flink Job

```bash
cd D:\dsai-fusion\pipelines\flink_router_job

py -3.10 -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt

# If any pip errors — uninstall and reinstall apache-flink
pip uninstall apache-flink
pip install apache-flink

python flink_oe_job.py
```

You should see `Starting Flink...` in the console.

---
---

# 🐳 DOCKER SETUP

## Prerequisites

- Docker Desktop installed and running
- All proto files present in each service's `protos/` folder

---

## Step 1 — Clone the Repository

```bash
git clone https://github.com/digitalsprint/dsai-fusion
cd dsai-fusion
git checkout work
```

---

## Step 2 — Configure Environment Variables

Create a `.env` file in the root of the project:

```env
# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
INPUT_TOPIC=input.text
OUTPUT_TOPIC=output.text

# gRPC Service Hosts
TOPIC_SERVICE_HOST=host.docker.internal
TOPIC_SERVICE_PORT=50051

SENTIMENT_SERVICE_HOST=host.docker.internal
SENTIMENT_SERVICE_PORT=50053

NER_SERVICE_HOST=host.docker.internal
NER_SERVICE_PORT=50054

GUARDRAIL_SERVICE_HOST=host.docker.internal
GUARDRAIL_SERVICE_PORT=50055

ANOMALY_SERVICE_HOST=host.docker.internal
ANOMALY_SERVICE_PORT=50056

VISION_SERVICE_HOST=host.docker.internal
VISION_SERVICE_PORT=50057

# Downstream Agent URLs these are dummy services we can replace with the original once
RAG_URL=http://host.docker.internal:9090/rag
API_URL=http://host.docker.internal:9090/api
CUSTOM_URL=http://host.docker.internal:9090/custom
```

---

## Step 3 — Add Volume Mount for File Uploads (Vision Agent)

In `docker-compose.yml` under `vision-agent`, add your local folder:

```yaml
vision-agent:
  volumes:
    - C:/Users/YourName/Downloads:/mnt/uploads
```

Then pass `/mnt/uploads/filename.pdf` as the `filePath` in requests.

---

## Step 4 — Build All Services

```bash
docker compose build --no-cache
```

To build a specific service only:

```bash
docker compose build --no-cache <service-name>

# Examples
docker compose build --no-cache flink-service
docker compose build --no-cache api-gateway
docker compose build --no-cache vision-agent
docker compose build --no-cache anomaly-agent
```

---

## Step 5 — Start All Services

```bash
docker compose up -d
```

Start in order if services have dependencies:

```bash
# Start Kafka first
docker compose up -d kafka

# Wait for Kafka to be ready (~10 seconds), then start everything else
docker compose up -d
```

---

## Step 6 — Verify Services Are Running

```bash
docker compose ps
```

You should see all containers with status `running`:

| Service              | Port  |
|----------------------|-------|
| kafka                | 9092  |
| api-gateway          | 8001  |
| flink-jobmanager     | 8081  |
| flink-taskmanager    | —     |
| flink-service        | —     |
| topic-agent          | 50051 |
| sentiment-agent      | 50053 |
| ner-agent            | 50054 |
| guardrail-agent      | 50055 |
| anomaly-agent        | 50056 |
| vision-agent         | 50057 |

---

## Step 7 — Verify Flink Job is Submitted

Open Flink UI → http://localhost:8081

You should see `Flink Enrichment + Routing Job` with status **RUNNING**.

If no job is running, check logs:

```bash
docker logs flink-service
```

---

## Step 8 — Test via Swagger UI

API Gateway Swagger → http://localhost:8001/docs

Send a test request to `/send`:

```json
{
  "correlation_id": "test-001",
  "user_id": "user1",
  "raw_query": "what is my order status with order id v2345",
  "user_roles": ["customer"],
  "label_type": "",
  "metadata": {
    "user_info": {
      "identity": { "user_id": "user1", "email": "user@example.com" }
    },
    "files": {
      "filePath": "/mnt/uploads/invoice.pdf"
    },
    "anomaly_features": [
      { "feature_name": "API_Call_Rate", "current_value": 150.5 },
      { "feature_name": "Error_Rate",    "current_value": 0.8 }
    ]
  }
}
```

---

## Useful Docker Commands

```bash
# View logs for a specific service
docker logs -f flink-service
docker logs -f api-gateway
docker logs -f vision-agent
docker logs -f anomaly-agent

# Restart a single service after code changes
docker compose build --no-cache flink-service
docker compose up -d flink-service

# Stop everything
docker compose down

# Stop and remove volumes
docker compose down -v

# Check inside a running container
docker exec -it api-gateway bash
docker exec -it flink-service bash
```

---

## Redeploying After Code Changes

```bash
# Rebuild and restart only the changed service
docker compose build --no-cache <service-name>
docker compose up -d <service-name>

# For Flink specifically — cancel old job and resubmit
docker compose stop flink-service
docker compose build --no-cache flink-service
docker compose up -d flink-service
```

---

## gRPC Port Reference

| Service        | Port  | Proto RPC            | Conditional                              |
|----------------|-------|----------------------|------------------------------------------|
| Topic Agent    | 50051 | `ClassifyTopic`      | No — always runs                         |
| Sentiment Agent| 50053 | `AnalyzeSentiment`   | No — always runs                         |
| NER Agent      | 50054 | `ExtractEntities`    | No — always runs                         |
| Guardrail Agent| 50055 | `CheckGuardrails`    | No — runs at API Gateway before Kafka    |
| Anomaly Agent  | 50056 | `DetectAnomaly`      | Yes — only if `metadata.anomaly_features` present |
| Vision Agent   | 50057 | `ExtractText`        | Yes — only if `metadata.files.filePath` present   |