# DS AI Spark ETL Framework

## Overview
This is a production-grade, configuration-driven Spark ETL framework designed for flexibility and scalability. It supports defining end-to-end data pipelines using YAML configurations without writing boilerplate code.

## Key Features
- **Configuration Driven:** Define environments, sources, pipelines, and jobs in YAML.
- **Modular Architecture:** Strict separation of concerns (Config, Bootstrap, Orchestration, Pipeline, Processors).
- **Extensible:** Easily add new stages by extending `BaseStage`.
- **Resilient:** Built-in retry mechanism and dummy fallback mode for ingestion allows local testing without external dependencies.
- **Observability:** Structured JSON logging, metrics, audit columns, and lineage hooks.
- **Silver/Bronze Layers:** Optimized for Lakehouse architecture (Gold layer removed as per requirements).

## Architecture
- `config/`: Configuration files (Env, Jobs, Pipelines, Sources).
- `src/bootstrap/`: Framework initialization (Config loading, DI, Context).
- `src/orchestration/`: Job control (Runner, Retry, Tracker, Metadata).
- `src/pipeline/`: Pipeline engine (Builder, Executor, Factory).
- `src/processors/`: Stage implementations (Ingestion, Cleaning, Transformation, etc.).
- `src/utils/`: Shared utilities.

## Getting Started

### Prerequisites
- Python 3.9+
- Java 8/11 (for Spark)

### Installation
```bash
pip install .
```

### Running Locally
To run a specific job in dev environment:

```bash
python -m etl.src.main --env dev --job-name order_bronze_job
```

### Running with Docker

1. **Build Image:**
   ```bash
   docker build -f framework/dsai-f2/dataprocessing/pipelines/etl/Dockerfile -t spark-etl .
   ```

2. **Run Container:**
   ```bash
   docker run -e ENV=dev -e JOB_NAME=order_bronze_job spark-etl
   ```

## Configuration Guide

### 1. Define Source (`config/sources/`)
Define connection details for JDBC, S3, FTP, etc.

### 2. Define Pipeline (`config/pipelines/`)
List the stages to execute. You can refer to `stage_groups` or individual stages.

```yaml
pipeline_name: "my_pipeline"
stages:
  - stage: "jdbc_ingestion_stage"
  - stage_group: "common_cleaning"
```

### 3. Define Job (`config/jobs/`)
Link a source and pipeline, and define job-specific parameters.

```yaml
job_name: "my_job"
source_config: "my_source"
pipeline_config: "my_pipeline"
```

## Adding New Processors

1. Create a new class extending `BaseStage` in `src/processors/`.
2. Implement `_execute(self, dataframe, context)`.
3. Register the stage at the end of the file:
   ```python
   StageRegistry.register("my_new_stage", MyNewStage)
   ```

## Dummy Fallback
Ingestion stages (`JdbcIngestionStage`, `S3IngestionStage`, etc.) automatically detect connection failures and generate dummy data. This ensures pipelines can be tested end-to-end locally without VPNs or live credentials.

## Telemetry
- **Logs:** JSON formatted logs printed to stdout.
- **Metrics:** basic metrics (duration, rows) captured in `StageResult`.
- **Metadata:** Job run history saved to `/tmp/metadata/job_history.json` (configurable).


==========================================================================
DS AI SPARK ETL FRAMEWORK (DSAI-F2) - GLOBAL DOCUMENTATION
==========================================================================

1. OVERVIEW
-----------
This is a production-grade, configuration-driven Spark ETL framework 
designed for Lakehouse architectures (Bronze & Silver layers). 
It follows a "Configuration over Code" philosophy, allowing end-to-end 
pipelines to be defined in YAML without writing boilerplate Python code.

2. KEY FEATURES
---------------
- Configuration Driven: Environments, Sources, Pipelines, and Jobs in YAML.
- Modular Architecture: Strict separation (Config, Bootstrap, Pipeline, Processors).
- Extensible: Add new stages easily by extending BaseStage.
- Resilient: Built-in retry mechanism and dummy fallback for local testing.
- Observability: Structured logging, row-count metrics, and audit columns.
- Optimized for Delta: Native support for Delta Lake Silver layer writing.

3. PROJECT STRUCTURE (TREE)
---------------------------
framework/dsai-f2/
├── dataprocessing/
│   └── pipelines/
│       └── embedding/              # Future Embedding Pipelines
│       └── etl/
│           ├── config/
│           │   ├── environments/   # env-specific configs
│           │   │   ├── dev.yaml
│           │   │   ├── qa.yaml
│           │   │   └── prod.yaml
│           │   ├── jobs/base/      # Job definitions
│           │   │   ├── base_bronze_job.yaml
│           │   │   └── base_silver_job.yaml
│           │   ├── pipelines/     # Pipeline flow definitions
│           │   │   ├── bronze_ingestion_pipeline.yaml
│           │   │   ├── enriched_silver_pipeline.yaml
│           │   │   ├── security_compliance_pipeline.yaml
│           │   │   ├── semi_structured_silver_pipeline.yaml
│           │   │   ├── structured_silver_pipeline.yaml
│           │   │   └── unstructured_pipeline.yaml
│           │   ├── sources/        # Source connection details
│           │   │   ├── filesystem/
│           │   │   │   └── base_filesystem_source.yaml
│           │   │   ├── streaming/
│           │   │   │   └── base_kafka_source.yaml
│           │   │   └── structured/
│           │   │       └── base_jdbc_source.yaml
│           │   ├── base_config.yaml
│           │   └── README.md
│           │
│           ├── src/
│           │   ├── bootstrap/      # App Initialization
│           │   │   ├── __init__.py
│           │   │   ├── config_loader.py
│           │   │   └── runtime_context.py
│           │   ├── orchestration/  # Job Monitoring
│           │   │   ├── __init__.py
│           │   │   ├── execution_tracker.py
│           │   │   ├── metadata_store.py
│           │   │   └── retry_handler.py
│           │   ├── pipeline/       # Core Engine
│           │   │   ├── __init__.py
│           │   │   ├── pipeline_builder.py
│           │   │   ├── pipeline_executor.py
│           │   │   ├── stage_factory.py
│           │   │   └── stage_registry.py
│           │   ├── processors/         # THE WORKER BEES
│           │   │   ├── __init__.py
│           │   │   ├── base/
│           │   │   │   ├── base_stage.py
│           │   │   │   └── stage_context.py
│           │   │   ├── common/
│           │   │   │   ├── __init__.py
│           │   │   │   ├── ingestion/
│           │   │   │   │   ├── jdbc_ingestion_stage.py
│           │   │   │   │   ├── s3_ingestion_stage.py
│           │   │   │   │   ├── kafka_ingestion_stage.py
│           │   │   │   │   └── bronze_writer_stage.py
│           │   │   │   ├── cleaning/
│           │   │   │   │   ├── null_handler_stage.py
│           │   │   │   │   ├── duplicate_removal_stage.py
│           │   │   │   │   ├── trim_columns_stage.py
│           │   │   │   │   └── data_standardization_stage.py
│           │   │   │   ├── validation/
│           │   │   │   │   ├── schema_validation_stage.py
│           │   │   │   │   ├── data_type_validation_stage.py
│           │   │   │   │   ├── range_validation_stage.py
│           │   │   │   │   └── mandatory_field_validation_stage.py
│           │   │   │   ├── transformation/
│           │   │   │   │   ├── column_rename_stage.py
│           │   │   │   │   ├── derived_column_stage.py
│           │   │   │   │   ├── json_flatten_stage.py
│           │   │   │   │   ├── explode_array_stage.py
│           │   │   │   │   └── type_cast_stage.py
│           │   │   │   ├── enrichment/
│           │   │   │   │   ├── join_dimension_stage.py
│           │   │   │   │   ├── lookup_enrichment_stage.py
│           │   │   │   │   └── external_api_enrichment_stage.py
│           │   │   │   ├── security/
│           │   │   │   │   ├── pii_masking_stage.py
│           │   │   │   │   ├── encryption_stage.py
│           │   │   │   │   └── column_level_security_stage.py
│           │   │   │   └── governance/
│           │   │   │       ├── audit_column_stage.py
│           │   │   │       ├── lineage_tracking_stage.py
│           │   │   │       ├── quality_metrics_stage.py
│           │   │   │       └── silver_writer_stage.py
│           │   │   └── custom/
│           │   │       ├── __init__.py
│           │   │       └── (Add Job Specific Stages Here)
│           │   ├── utils/          # Shared Helpers
│           │   │   ├── __init__.py
│           │   │   ├── constants.py
│           │   │   ├── delta_utils.py
│           │   │   ├── exceptions.py
│           │   │   ├── logger.py
│           │   │   └── spark_builder.py
│           │   ├── __init__.py
│           │   └── etl_launcher.py  # Main Entry Point
│           │
│           ├── Dockerfile
│           ├── entrypoint.sh
│           ├── main.py              # Wrapper for launcher
│           ├── pyproject.toml
│           └── README.md

4. TECHNICAL EXECUTION FLOW
---------------------------
STEP 1: Trigger -> 'etl_launcher.py' is executed with --env and --job.
STEP 2: Config Merge -> 'ConfigLoader' merges Base + Env + Source + Pipeline.
STEP 3: Discovery -> Launcher scans 'processors/' and registers all stages.
STEP 4: Build -> 'PipelineBuilder' creates stage objects via 'StageFactory'.
STEP 5: Execute -> 'PipelineExecutor' runs the loop, passing DataFrames 
                  between stages and handling retries/errors.

5. ERROR HANDLING & BATCHING
----------------------------
- RETRY LOGIC: Transient errors (S3/DB timeouts) are retried based on 
  'max_attempts' defined in config/base_config.yaml.
- DUMMY FALLBACK: Ingestion stages generate sample data if connections 
  fail, allowing local testing without VPN/Live DBs.
- BATCHING: Spark divides data (e.g., 10k records) into partitions. 
  Failure in one partition triggers automatic re-computation by Spark.
- DLQ: Bad records can be routed to an 'error_table' via validation stages.

6. GETTING STARTED
------------------
Prerequisites: Python 3.9+, Java 8/11, Apache Spark 3.x.

Run Locally:
$ python src/etl_launcher.py --env dev --job order_silver_job

Run with Docker:
1. Build: docker build -t spark-etl .
2. Run:   docker run -e ENV=dev -e JOB_NAME=order_bronze_job spark-etl

7. CONFIGURATION GUIDE
----------------------
1. Define Source (config/sources/): Define JDBC/S3 path and format.
2. Define Pipeline (config/pipelines/): List stages (e.g. null_handler).
3. Define Job (config/jobs/): Link a Source to a Pipeline.

8. ADDING NEW PROCESSORS
------------------------
1. Create a class in 'src/processors/custom/' extending 'BaseStage'.
2. Implement 'execute(self, df)'.
3. Use '@StageRegistry.register("alias_name")' decorator.
4. Import the file in 'src/processors/custom/__init__.py'.

==========================================================================
DSAI-F2 FRAMEWORK | Engineered for Scale and Reliability
==========================================================================