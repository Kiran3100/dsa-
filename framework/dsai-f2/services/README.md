# Orchestration Engine — Service Documentation

## Architecture Overview

```
Client
  │
  ▼
API Gateway (port 8001)
  │  ① Guardrail gRPC check (port 50055) — blocks before Kafka
  │
  ▼
Kafka → input.text
  │
  ▼
Flink Orchestration Engine
  │  ② Vision gRPC (port 50057)     — runs first if file present
  │  ③ Topic gRPC (port 50051)      ─┐
  │  ④ Sentiment gRPC (port 50053)  ─┤ parallel
  │  ⑤ NER gRPC (port 50054)        ─┤ async
  │  ⑥ Anomaly gRPC (port 50056)   ─┘ conditional
  │
  ▼
Kafka → processing.text
  │
  ▼
Router logic
  │  Routes based on primary_topic → RAG / API / Custom
  │
  ▼
Kafka → output.text
  │
  ▼
API Gateway → Response to Client
```

---

## Services

---

### 1. Guardrail Agent
**Port:** `50056`  
**Proto RPC:** `CheckGuardrails(GuardrailRequest) → GuardrailResponse`

#### What it does
First line of defence before anything enters the pipeline. The API Gateway calls this service **synchronously before publishing to Kafka**. If the request is flagged, it is blocked immediately and never reaches Flink.

#### Steps
1. API Gateway receives a `/send` request from the client
2. Before publishing to Kafka, `GuardrailClient.check()` is called with `correlation_id`, `user_id`, `raw_query`
3. Guardrail service runs checks (content policy, rate limit, auth, etc.) via an LLM pipeline
4. Returns `allowed=True` or `allowed=False` with `blocked_by`, `reason`, `message`
5. If `allowed=False` → API Gateway returns a blocked response immediately, Kafka is never touched
6. If `allowed=True` → request proceeds to Kafka `input.text`

#### Request (FlinkEvent)
```json
{
  "correlation_id": "abc123",
  "user_id": "user1",
  "raw_query": "what is my order status"
}
```

#### Response
```json
{
  "allowed": false,
  "blocked_by": "content_policy",
  "reason": "Query contains restricted content",
  "message": "This request has been blocked"
}
```

---

### 2. Topic Agent
**Port:** `50051`  
**Proto RPC:** `ClassifyTopic(FlinkEvent) → TopicResponse`

#### What it does
Classifies the `raw_query` into a predefined topic category. The result (`primary_topic`) is used by the Router Service to decide which downstream agent (RAG, API, Custom) to call.

#### Steps
1. Flink `EnrichmentMapper` calls `TopicClient.classify()` in parallel with Sentiment and NER
2. Sends the full `FlinkEvent` payload via gRPC
3. Topic agent runs zero-shot or fine-tuned classification on `raw_query`
4. Returns `primary_topic` (e.g. `order status`, `billing issue`) and `confidence_score`
5. Result stored in `metadata.agents.topic`
6. Router reads `metadata.agents.topic.primary_topic` to determine routing

#### Request (FlinkEvent)
```json
{
  "correlation_id": "abc123",
  "user_id": "user1",
  "raw_query": "what is my order status with order id v2345",
  "metadata": { ... }
}
```

#### Response
```json
{
  "correlation_id": "abc123",
  "primary_topic": "order status",
  "confidence_score": 0.98
}
```

---

### 3. Sentiment Agent
**Port:** `50053`  
**Proto RPC:** `AnalyzeSentiment(FlinkEvent) → SentimentResponse`

#### What it does
Detects the emotional tone of the `raw_query`. Helps downstream agents personalize responses — e.g. a frustrated customer with `NEGATIVE` sentiment may be prioritised differently.

#### Steps
1. Flink calls `SentimentClient.analyze()` in parallel with Topic and NER
2. Sends the full `FlinkEvent` payload via gRPC
3. Sentiment agent runs sentiment analysis model on `raw_query`
4. Returns `overall_sentiment` (`POSITIVE`, `NEGATIVE`, `NEUTRAL`) and `confidence_score`
5. Result stored in `metadata.agents.sentiment`

#### Request (FlinkEvent)
```json
{
  "correlation_id": "abc123",
  "raw_query": "I am very unhappy with my order",
  "metadata": { ... }
}
```

#### Response
```json
{
  "correlation_id": "abc123",
  "overall_sentiment": "NEGATIVE",
  "confidence_score": 0.99
}
```

---

### 4. NER Agent (Named Entity Recognition)
**Port:** `50054`  
**Proto RPC:** `ExtractEntities(FlinkEvent) → NERResponse`

#### What it does
Extracts structured entities from the `raw_query` such as order IDs, dates, product names, amounts, and locations. These entities give downstream agents concrete data to act on instead of raw natural language.

#### Steps
1. Flink calls `NERClient.extract()` in parallel with Topic and Sentiment
2. Sends the full `FlinkEvent` payload via gRPC
3. NER agent runs entity extraction model on `raw_query`
4. Returns list of `extracted_entities` — each with `entity_type`, `word`, `score`
5. Result stored in `metadata.agents.ner`

#### Request (FlinkEvent)
```json
{
  "correlation_id": "abc123",
  "raw_query": "what is my order status with order id v2345",
  "metadata": { ... }
}
```

#### Response
```json
{
  "correlation_id": "abc123",
  "extracted_entities": [
    { "entity_type": "ORDER_ID", "word": "v2345", "score": 1.0 }
  ],
  "entity_count": 1
}
```

---

### 5. Anomaly Agent
**Port:** `50056`  
**Proto RPC:** `DetectAnomaly(FlinkEvent) → AnomalyResponse`

#### What it does
Detects anomalies in numerical feature data passed via `metadata.anomaly_features`. This is a **conditional service** — only called when `anomaly_features` is present in the metadata. Useful for fraud detection, performance monitoring, and alerting.

#### Steps
1. Flink checks `metadata.anomaly_features` — if empty, service is skipped
2. If features present, `AnomalyClient.detect()` is added to the parallel task list
3. Features are extracted from `metadata["anomaly_features"]` using bracket access (protobuf Struct)
4. Anomaly model runs against the features with a configured threshold
5. Returns `is_anomaly`, `anomaly_score`, `primary_metric`, and `details`
6. Result stored in `metadata.agents.anomaly`

#### Request (FlinkEvent)
```json
{
  "correlation_id": "abc123",
  "metadata": {
    "anomaly_features": [
      { "feature_name": "API_Call_Rate", "current_value": 150.5 },
      { "feature_name": "Error_Rate",    "current_value": 0.8 }
    ]
  }
}
```

#### Response
```json
{
  "correlation_id": "abc123",
  "is_anomaly": true,
  "primary_metric": "API_Call_Rate",
  "anomaly_score": 0.97,
  "details": { "threshold": 0.95, "exceeded_by": 0.02 }
}
```

---

### 6. Vision Agent
**Port:** `50057`  
**Proto RPC:** `ExtractText(FlinkEvent) → VisionResponse`

#### What it does
Extracts text from files — images (OCR via Tesseract), PDFs (PyMuPDF with OCR fallback), and DOCX files. This is a **conditional service** — only called when `metadata.files.filePath` is present. Extracted text is **appended to `raw_query`** before Topic, Sentiment, and NER run, so all agents benefit from the file content.

#### Steps
1. Flink checks `metadata.files.filePath` (also handles `filepath` lowercase)
2. If file path present, `VisionClient.extract()` is called **first** before other agents
3. File path is extracted from `request.metadata["files"]["filePath"]` on the server side
4. Vision service reads the file:
   - `.png/.jpg/.jpeg` → Tesseract OCR
   - `.pdf` → PyMuPDF text extraction with OCR fallback for image-based PDFs
   - `.docx` → python-docx paragraph extraction
   - `https://` URL → downloads file first then extracts
5. Returns `extracted_text`, `file_name`, `file_type`, `char_count`
6. Extracted text appended to `raw_query`: `"{original_query}\n\nExtracted Content:\n{text}"`
7. Enriched `raw_query` passed to Topic, Sentiment, NER for better classification
8. Result stored in `metadata.agents.vision`

> **Note:** Docker containers cannot access Windows local paths directly. Mount a volume in `docker-compose.yml` and pass the container path:
> ```yaml
> volumes:
>   - C:/Users/PreetiPal/Downloads:/mnt/uploads
> ```
> Then pass `"filePath": "/mnt/uploads/myfile.pdf"` — or use a `https://` URL directly.

#### Request (FlinkEvent)
```json
{
  "correlation_id": "abc123",
  "metadata": {
    "files": {
      "filePath": "/mnt/uploads/Pan Card.png"
    }
  }
}
```

#### Response
```json
{
  "correlation_id": "abc123",
  "extracted_text": "Name: John Doe\nDOB: 01/01/1990\nPAN: ABCDE1234F",
  "file_name": "Pan Card.png",
  "file_type": "image",
  "char_count": 48,
  "success": true
}
```

---

## gRPC Port Reference

| Service    | Port  | RPC Method          | Conditional |
|------------|-------|---------------------|-------------|
| Topic      | 50051 | `ClassifyTopic`     | No — always runs |
| Sentiment  | 50053 | `AnalyzeSentiment`  | No — always runs |
| NER        | 50054 | `ExtractEntities`   | No — always runs |
| Guardrail  | 50055 | `CheckGuardrails`   | No — runs at API Gateway before Kafka |
| Anomaly    | 50056 | `DetectAnomaly`     | Yes — only if `metadata.anomaly_features` present |
| Vision     | 50057 | `ExtractText`       | Yes — only if `metadata.files.filePath` present |

---

## Full Payload Example

```json
{
  "correlation_id": "abc123",
  "user_id": "user1",
  "raw_query": "what is my order status with order id v2345",
  "user_roles": ["customer"],
  "label_type": "",
  "metadata": {
    "user_info": {
      "identity": { "user_id": "user1", "email": "user@example.com" },
      "auth": { "api_key": "key123" }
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
