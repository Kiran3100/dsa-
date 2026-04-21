# 🏛️ Pipeline Execution Patterns

The framework utilizes a **Pattern-Based Architecture**. Instead of writing custom code for every dataset, developers select from **6 Pre-defined Master Patterns**.

## 📋 Pattern Matrix

| Pattern Name | Source Type | Primary Goal | Key Transformations |
| :--- | :--- | :--- | :--- |
| **Bronze Ingestion** | JDBC, S3, Kafka, FTP | Raw Landing | Audit Columns, Metadata Tagging |
| **Structured Silver** | Bronze Delta | Data Hygiene | Null Handling, De-duplication, Type Casting |
| **Semi-Structured** | JSON, Kafka, XML | Schema Flattening | JSON Parsing, Array Exploding |
| **Enriched Silver** | Silver/Bronze Delta | Business Logic | Joins, Lookups, Calculated Columns |
| **Security & Compliance** | Sensitive Tables | Governance | PII Masking, Encryption, Access Control |
| **Unstructured** | Images, PDFs, Text | AI/ML Readiness | OCR, Metadata Extraction, API Enrichment |

---

## 🔍 Detailed Pattern Definitions

### 1. 🥉 Bronze Ingestion (The Raw Copy)
* **Purpose**: Performs a 1-to-1 move from external source systems to the Data Lake.
* **Logic**: Maintains an exact "Source of Truth" in the Bronze layer. This allows for historical reprocessing if business logic changes.
* **Best For**: Initial landing of RDBMS tables, flat files, and real-time event streams.

### 2. 🥈 Structured Silver (The Cleaning Factory)
* **Purpose**: Transforms raw data into a standardized, "Analytic-ready" format.
* **Logic**: Executes a fixed sequence of hygiene steps: `Trim` -> `Null Handling` -> `Duplicate Removal` -> `Type Casting`.
* **Best For**: Standardizing RDBMS data after it has been ingested into Bronze.

### 3. 🧩 Semi-Structured (The Parser)
* **Purpose**: Converts complex, nested data (JSON/XML) into flat relational tables.
* **Logic**: Uses `json_flatten` and `explode` processors to break down deep-nested objects into standard rows and columns.
* **Best For**: Kafka event streams, Webhooks, and REST API responses.

### 4. 🚀 Enriched Silver (Business Logic & Joins)
* **Purpose**: Adds business intelligence and context to the datasets.
* **Logic**: Joins primary transaction data with master dimension tables and calculates complex derived metrics (e.g., Year-over-Year growth).
* **Best For**: Creating "Gold-ready" datasets for BI reporting and feature engineering.

### 5. 🛡️ Security & Compliance (The Vault)
* **Purpose**: Ensures Data Privacy and Regulatory Compliance (GDPR/HIPAA).
* **Logic**: Focuses on data protection. It applies SHA-256 masking or encryption to sensitive columns and maintains rigorous audit lineage.
* **Best For**: Processing HR records, Finance data, and Personally Identifiable Information (PII).

### 6. 🧠 Unstructured (AI/OCR & Metadata)
* **Purpose**: Extracts meaningful insights from non-tabular files like Images or PDFs.
* **Logic**: Interfaces with external AI/ML services (OCR/NLP) to extract text and attributes, storing the resulting metadata in Delta tables.
* **Best For**: Document AI pipelines, RAG-based search, and Image analytics.

---

> **💡 Developer Note**: 
> If a use-case does not fit these 6 patterns, define a custom sequence by creating a new YAML file in `config/pipelines/` and listing the required processors in the desired execution order.