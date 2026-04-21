# RAG Framework (v1)

**(RAG) framework** designed for **multi-tenant environments**, **secure data isolation**, **observability**, and **extensibility**.

This framework supports:

* Document ingestion
* Semantic retrieval
* Optional reranking
* LLM-based answer generation
* Offline evaluation driven by telemetry



---

## 📌 Overview

The **RAG Framework** enables **grounded, context-aware LLM responses** by combining:

* Document ingestion and chunking
* Vector-based semantic retrieval
* Metadata-based access control
* Optional reranking
* LLM-based answer generation
* Telemetry-driven evaluation

It is designed for **enterprise-scale usage** where:

* Multiple tenants coexist
* Data isolation is mandatory
* Observability and auditability are required
* Infrastructure must be containerized

---

## 🏗 Architecture

The application follows a **layered architecture**:

* **API Layer** – FastAPI endpoints
* **Application Layer** – Ingestion, Retrieval, Rerank, LLM orchestration
* **Domain Layer** – Request & metadata models
* **Infrastructure Layer** – Vector DB, file loaders, LLM providers
* **Telemetry & Eval Layer** – Logging and offline evaluation
* **Runtime Layer** – Docker & Docker Compose
---

## ✨ Key Features

* Multi-tenant and multi-user isolation
* Public and private document handling
* Config-driven vector store and LLM selection
* Metadata-aware semantic search
* Optional reranking
* End-to-end telemetry
* Offline evaluation pipeline
* Docker-first deployment

---

## 🔌 API Capabilities

The RAG service exposes a **unified API** that supports:

* **Injection** – Index documents into the vector store
* **Retrieval** – Query indexed documents using natural language
* **Mixed Mode** – Inject and retrieve in a single request

All requests are:

* Correlation-ID driven
* Compatible with upstream *pyFlink-style payloads*
* Adapted internally using a **clean adapter layer**

---

## 📥 Ingestion Pipeline

### Supported Inputs

* PDF files
* Text files

### Processing Steps

1. File loading (pluggable loaders)
2. Text extraction
3. Chunking
4. Metadata enrichment
5. Vector embedding
6. Storage in vector DB

### Access Control

#### Public Documents

* Indexed into **shared tenant collections**

#### Private Documents

* Indexed into **user-specific collections**

### Collection Naming Strategy

```text
Shared:
tenant_<tenant_id>_shared_collection

Private:
tenant_<tenant_id>_user_<user_id>_collection
```

> ⚠️ Existing collections are **never overwritten** — new data is appended safely.

---

## 🔍 Retrieval Pipeline

### Semantic Search

* Query embeddings generated at runtime
* Vector similarity search against **Qdrant**
* Configurable `top_k` results

### Metadata Filtering

Strict enforcement of:

* Tenant isolation
* User isolation
* Access-level (public / private)

✅ Guarantees **no cross-tenant or cross-user data leakage**

### Context Construction

* Retrieved chunks merged into a clean context block
* Context passed downstream to the LLM for grounded answers

---

## 🔄 Reranking

* Optional reranking stage
* Executed only when:

  * Reranking is enabled
  * Multiple candidate chunks are retrieved

### Rerank Telemetry Captures

* Original ranking
* Reranked order
* Rerank scores

> ℹ️ Rerank effectiveness depends on dataset size and chunk volume.

---

## 🧠 LLM Orchestration

* Pluggable LLM provider via **factory pattern**
* Current implementation uses **OpenAI**
* Prompt-driven answer generation
* Safe fallback behavior when no relevant context is found
* Secrets managed via environment variables

---

## 📊 Telemetry & Observability

Telemetry is captured at **every stage**:

| Stage          | File                        |
| -------------- | --------------------------- |
| Retrieval      | `telemetry/retrieval.jsonl` |
| Rerank         | `telemetry/rerank.jsonl`    |
| LLM Generation | `telemetry/llm.jsonl`       |

Each telemetry record is:

* Correlation-ID aware
* Structured (JSONL)
* Suitable for offline analysis

---

## 🧪 Evaluation Pipeline

An **offline evaluation pipeline** analyzes telemetry to compute:

* Zero-hit rate
* Non-empty context rate
* Groundedness score
* Rerank execution metrics

### Characteristics

* Runs independently of live traffic
* No runtime overhead
* CI / scheduled job friendly

---

## ❤️ Health & Runtime Checks

### `/health` Endpoint

* Confirms service availability
* Verifies Qdrant connectivity

### Docker Healthcheck

* Integrated via Dockerfile
* Enables orchestration platforms to detect unhealthy containers

---

## 🐳 Docker Deployment

The application is **fully containerized**.

### Components

* RAG service container
* Qdrant vector database container

### Orchestration

* Docker Compose for local & prod parity
* Persistent volumes for Qdrant storage
* Environment-based configuration

### File Ingestion

* Host directories mounted into container
* Enables ingestion of real PDFs & text files

---

## ⚙️ Configuration

Configuration is managed through:

* YAML config files (LLM, rerank, etc.)
* Environment variables (`.env`)

🔒 No secrets are baked into Docker images.

---

## 🧩 Extensibility

Designed for future growth:

* Add vector DBs (Pinecone, Weaviate, FAISS)
* Add new LLM providers
* Integrate object storage (S3, GCS)
* Integrate OpenTelemetry
* Support async workflows and callbacks

### Design Patterns Used

* Factory Pattern
* Adapter Pattern
* Service Layer
* Clean separation of concerns

---

## 📘 API Documentation

**Swagger UI:**

```
http://localhost:8000/docs
```

---

## 📐 Diagrams

> Replace these placeholders with your exported diagrams.

* **RAG Service – Class Diagram**
![Image](/framework/dsai-f2/services/rag_agent/document/image/RAG_Framework_Class_Diagram.drawio.png)

* **RAG Service – Component Diagram**
![Image](/framework/dsai-f2/services/rag_agent/document/image/RAG_Framework_flow_diagram.drawio.png)

* **RAG Service – Sequence Diagram**
![Image](/framework/dsai-f2//services/rag_agent/document/image/RAG_Framework_Sequence_diagram.drawio.png)

---

## ✅ Pipeline Validation Scenarios

### Injection Pipeline Validation

* Public file injection
    Payload

        {
        "correlation_id": "inject-public-001",
        "files": [
          {
            "file_name": "haripriya_resume_public.pdf",
            "file_type": "pdf",
            "size": 204800,
            "access_level": "public",
            "storage_provider_id": "internal_storage",
            "file_path": "/data/uploads/haripriya_resume_public.pdf"
          }
        ],
        "user_info": {
          "identity": {
            "user_id": "A101",
            "tenant_id": "DSAI1000",
            "name": "Haripriya",
            "email": "haripriya@gmail.com"
          }
        }
      }
      Expected Outcome
      •	Collection created:
      •	tenant_dsai1000_shared_collection
      •	Vectors inserted
      •	Telemetry: no retrieval logs
      •	Response:
      •	"status": "SUCCESS"

* Private file injection
    Payload

      {
        "correlation_id": "inject-private-001",
        "files": [
          {
            "file_name": "haripriya_resume_private.pdf",
            "file_type": "pdf",
            "size": 204800,
            "access_level": "private",
            "storage_provider_id": "internal_storage",
            "file_path": "/data/haripriya_resume_private.pdf"
          }
        ],
        "user_info": {
          "identity": {
            "user_id": "A101",
            "tenant_id": "DSAI1000",
            "name": "Haripriya",
            "email": "haripriya@gmail.com"
          }
        }
      }
      Expected Outcome
      •	Collection created:
      •	tenant_dsai1000_user_a101_collection
      •	Metadata includes:
      •	tenant_id, user_id, access_level=private
      •	Response SUCCESS

* Batch injection - Multiple file
    Payload

        {
          "correlation_id": "inject-multi-001",
          "files": [
            {
              "file_name": "resume.pdf",
              "file_type": "pdf",
              "size": 204800,
              "access_level": "private",
              "storage_provider_id": "internal_storage",
              "file_path": "/data/resume.pdf"
            },
            {
              "file_name": "skills.txt",
              "file_type": "txt",
              "size": 1024,
              "access_level": "private",
              "storage_provider_id": "internal_storage",
              "file_path": "/data/skills.txt"
            }
          ],
          "user_info": {
            "identity": {
              "user_id": "A101",
              "tenant_id": "DSAI1000"
            }
          }
        }
        Expected Outcome
        •	Both files chunked
        •	Both indexed
        •	Single collection used
        •	SUCCESS response

### Retrieval Pipeline Validation

* Public data retrieval
    Payload

        {
          "correlation_id": "retrieve-public-001",
          "raw_text_query": "Who was Mahatma Gandhi",
          "conversation_type": "public", # public|private|temp
          "user_info": {
            "identity": {
              "user_id": "A999",
              "tenant_id": "DSAI1000"
            }
          }
        }
        Expected Outcome
        •	Hits > 0
        •	Access to public data
        •	Answer grounded in public document
        •	Telemetry:
        o	retrieval.jsonl
        o	rerank.jsonl
        o	llm.jsonl

* Private data retrieval (same user)
  Payload

      {
        "correlation_id": "retrieve-private-001",
        "raw_text_query": "Who was Mahatma Gandhi",
        "conversation_type": "private", # public|private|temp
        "user_info": {
          "identity": {
            "user_id": "A101",
            "tenant_id": "DSAI1000"
          }
        }
      }
      Expected Outcome
      •	Hits > 0
      •	Private + public content retrieved
      •	Reranking applied
      •	Context non-empty
      •	Answer specific


* Private data isolation (different user)
    Payload

      {
        "correlation_id": "retrieve-private-deny-001",
        "raw_text_query": "Who was Mahatma Gandhi",
        "conversation_type": "private", # public|private|temp
        "user_info": {
          "identity": {
            "user_id": "A102",
            "tenant_id": "DSAI1000"
          }
        }
      }
      Expected Outcome
      •	Hits from public only
      •	Private data excluded
      •	Answer generic or partial
      •	NO data leak

### Mixed Pipeline

* Inject + retrieve in same request
    Payload

      {
        "correlation_id": "mixed-001",
        "files": [
          {
            "file_name": "latest_resume.pdf",
            "file_type": "pdf",
            "size": 204800,
            "access_level": "private",
            "storage_provider_id": "internal_storage",
            "file_path": "/data/latest_resume.pdf"
          }
        ],
        "raw_text_query": "Who was Mahatma Gandhi",
        "conversation_type": "private", # public|private|temp
        "user_info": {
          "identity": {
            "user_id": "A101",
            "tenant_id": "DSAI1000"
          }
        }
      }
      Expected Outcome
      •	Injection runs first
      •	Retrieval sees newly ingested data
      •	Answer reflects latest file
      •	Telemetry logs all stages

### Edge & Failure Cases

* Retrieval with no data
  Payload

      {
        "correlation_id": "retrieve-empty-001",
        "raw_text_query": "Who was Mahatma Gandhi",
        "conversation_type": "private", # public|private|temp
        "user_info": {
          "identity": {
            "user_id": "UNKNOWN",
            "tenant_id": "UNKNOWN"
          }
        }
      }
      Expected Outcome
      •	hits_count = 0
      •	context empty
      •	Safe fallback answer
      •	status = SUCCESS (not FAILURE)

  * Invalid payload handling
    
    Payload

        {
          "correlation_id": "invalid-001",
          "raw_text_query": "Who was Mahatma Gandhi"
        }
        Expected Outcome
        •	status = FAILURE
        •	error returned
        •	No crash
---