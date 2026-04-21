# DSAI-F2: Unified ETL Framework Documentation

---

# 1. OVERVIEW

DSAI-F2 is a **metadata-driven Spark ETL framework** designed for **Bronze → Silver → Gold** data processing in a lakehouse architecture.

The framework follows the principle of:

**Configuration over Code**

This means pipelines are built using **YAML configuration files** instead of writing new Python code for common transformations.

### Key Capabilities

* Metadata-driven pipelines
* Modular stage architecture
* Environment-based configuration
* Spark-based distributed processing
* Automatic retries and failure tracking
* Stage-level observability

---

# 2. PROJECT STRUCTURE

```
framework/dsai-f2/
├── dataprocessing/
│   └── pipelines/
│       └── embedding/              # Future Embedding Pipelines
│       └── etl/
│           ├── config/
│           │   ├── environments/   # Environment specific configs
│           │   │   ├── dev.yaml
│           │   │   ├── qa.yaml
│           │   │   └── prod.yaml
│           │   │
│           │   ├── jobs/base/      # Job definitions
│           │   │   ├── base_bronze_job.yaml
│           │   │   └── base_silver_job.yaml
│           │   │
│           │   ├── pipelines/      # Pipeline definitions
│           │   │   ├── bronze_ingestion_pipeline.yaml
│           │   │   ├── enriched_silver_pipeline.yaml
│           │   │   ├── structured_silver_pipeline.yaml
│           │   │   ├── semi_structured_silver_pipeline.yaml
│           │   │   ├── security_compliance_pipeline.yaml
│           │   │   └── unstructured_pipeline.yaml
│           │   │
│           │   ├── sources/
│           │   │   ├── filesystem/
│           │   │   │   └── base_filesystem_source.yaml
│           │   │   ├── streaming/
│           │   │   │   └── base_kafka_source.yaml
│           │   │   └── structured/
│           │   │       └── base_jdbc_source.yaml
│           │   │
│           │   ├── base_config.yaml
│           │   └── README.md
│           │
│           ├── src/
│           │   ├── bootstrap/
│           │   │   ├── config_loader.py
│           │   │   └── runtime_context.py
│           │   │
│           │   ├── orchestration/
│           │   │   ├── execution_tracker.py
│           │   │   ├── metadata_store.py
│           │   │   └── retry_handler.py
│           │   │
│           │   ├── pipeline/
│           │   │   ├── pipeline_builder.py
│           │   │   ├── pipeline_executor.py
│           │   │   ├── stage_factory.py
│           │   │   └── stage_registry.py
│           │   │
│           │   ├── processors/
│           │   │   ├── base/
│           │   │   │   ├── base_stage.py
│           │   │   │   └── stage_context.py
│           │   │   │
│           │   │   ├── common/
│           │   │   │   ├── ingestion/
│           │   │   │   ├── cleaning/
│           │   │   │   ├── validation/
│           │   │   │   ├── transformation/
│           │   │   │   ├── enrichment/
│           │   │   │   ├── security/
│           │   │   │   └── governance/
│           │   │   │
│           │   │   └── custom/
│           │   │
│           │   ├── utils/
│           │   │   ├── constants.py
│           │   │   ├── logger.py
│           │   │   └── spark_builder.py
│           │   │
│           │   └── etl_launcher.py
│           │
│           ├── Dockerfile
│           ├── entrypoint.sh
│           ├── main.py
│           └── pyproject.toml
```

---

# 3. EXECUTION FLOW (STEP-BY-STEP)

### STEP 1 — Job Trigger

Pipeline execution starts from the launcher.

Example command:

```
python src/etl_launcher.py --env dev --job order_bronze_job
```

Parameters:

| Argument | Description            |
| -------- | ---------------------- |
| env      | Target environment     |
| job      | Job configuration file |

---

# 4. CONFIG LOADING (ConfigLoader)

The **ConfigLoader** reads multiple YAML files and merges them into one runtime configuration.

### Files Loaded

1. Job configuration
2. Pipeline configuration
3. Source configuration
4. Environment configuration
5. Base configuration

These files are merged into **one unified configuration dictionary** called:

```
full_config
```

---

# Example: Job Configuration

```
config/jobs/order_bronze_job.yaml
```

```yaml
job:
  name: order_bronze_job

pipeline: bronze_ingestion_pipeline

source:
  connection: orders_db
  database: inventory
  table: orders

target:
  format: delta
  path: bronze/orders
```

---

# Example: Pipeline Configuration

```
config/pipelines/bronze_ingestion_pipeline.yaml
```

```yaml
stages:
  - jdbc_ingestion
  - audit_columns
  - quality_metrics
  - bronze_writer
```

---

# Example: Final Merged Runtime Configuration

After ConfigLoader merges all YAML files, the framework produces a dictionary like:

```python
full_config = {

    "job": {
        "name": "order_bronze_job"
    },

    "pipeline": "bronze_ingestion_pipeline",

    "stages": [
        "jdbc_ingestion",
        "audit_columns",
        "quality_metrics",
        "bronze_writer"
    ],

    "source": {
        "table": "orders",
        "database": "inventory"
    },

    "target": {
        "format": "delta",
        "path": "bronze/orders"
    },

    "connections": {
        "orders_db": {...}
    },

    "spark": {
        "spark.executor.memory": "4g"
    }
}
```

This **single configuration object** is passed throughout the entire framework.

---

# 5. PROCESSOR DISCOVERY (StageRegistry)

The framework dynamically discovers all processing stages.

The launcher scans:

```
src/processors/
```

Each stage registers itself using:

```python
@StageRegistry.register("jdbc_ingestion")
class JdbcIngestionStage(BaseStage):
```

Registry Example:

```
StageRegistry = {
  "jdbc_ingestion": JdbcIngestionStage,
  "audit_columns": AuditColumnStage,
  "quality_metrics": QualityMetricsStage,
  "bronze_writer": BronzeWriterStage
}
```

This allows pipelines to reference stages **by name in YAML**.

---

# 6. PIPELINE BUILDING (PipelineBuilder)

The PipelineBuilder converts YAML stage names into **live Python stage objects**.

Example:

Pipeline YAML:

```
stages:
  - jdbc_ingestion
  - audit_columns
  - quality_metrics
  - bronze_writer
```

PipelineBuilder converts this into:

```
[
  JdbcIngestionStage(),
  AuditColumnStage(),
  QualityMetricsStage(),
  BronzeWriterStage()
]
```

---

# 7. PIPELINE EXECUTION (PipelineExecutor)

The executor runs each stage sequentially.

Execution flow:

```
Source Database
      │
      ▼
JdbcIngestionStage
      │
      ▼
AuditColumnStage
      │
      ▼
QualityMetricsStage
      │
      ▼
BronzeWriterStage
      │
      ▼
Delta Table (Bronze Layer)
```

Each stage receives a **Spark DataFrame** from the previous stage.

Example execution loop:

```
df = None

for stage in stages:
    df = stage.execute(df)
```

---

# 8. FILE DESCRIPTIONS

| File                 | Responsibility                       |
| -------------------- | ------------------------------------ |
| etl_launcher.py      | CLI entry point                      |
| config_loader.py     | Loads and merges YAML configurations |
| runtime_context.py   | Stores runtime state                 |
| stage_registry.py    | Registers stage implementations      |
| stage_factory.py     | Converts YAML stage names to objects |
| pipeline_builder.py  | Constructs execution pipeline        |
| pipeline_executor.py | Executes pipeline stages             |
| retry_handler.py     | Retry logic for failures             |
| logger.py            | Standard logging utilities           |

---

# 9. ERROR HANDLING

### Retry Mechanism

Stages retry automatically if failures occur.

Example:

```
retry_count: 3
retry_backoff_seconds: 60
```

---

### Dead Letter Queue (DLQ)

Invalid records can be redirected to an **error table** without stopping the pipeline.

---

### Spark Fault Tolerance

Spark automatically recomputes failed partitions using **lineage DAG**.

Example:

```
10,000 rows
↓
Spark partitions
↓
One partition fails
↓
Spark recomputes only that partition
```

---

# 10. ADDING A NEW PIPELINE

Create:

```
config/pipelines/new_pipeline.yaml
```

Example:

```yaml
stages:
  - jdbc_ingestion
  - null_handler
  - duplicate_removal
  - silver_writer
```

---

# 11. ADDING A NEW JOB

Create:

```
config/jobs/order_silver_job.yaml
```

```yaml
pipeline: structured_silver_pipeline
source: bronze_orders
target: silver_orders
```

---

# 12. ADDING CUSTOM LOGIC

Steps:

1. Create a file:

```
src/processors/custom/my_custom_stage.py
```

2. Implement stage:

```python
@StageRegistry.register("my_custom_stage")
class MyCustomStage(BaseStage):

    def execute(self, df):
        return df
```

3. Use it in pipeline YAML:

```yaml
stages:
  - jdbc_ingestion
  - my_custom_stage
  - bronze_writer
```

---

# 13. ARCHITECTURE SUMMARY

```
CLI Trigger
     │
     ▼
ConfigLoader
     │
     ▼
StageRegistry (discover processors)
     │
     ▼
PipelineBuilder
     │
     ▼
PipelineExecutor
     │
     ▼
Spark Engine
     │
     ▼
Bronze / Silver / Gold Tables
```

---

# DOCUMENT END
