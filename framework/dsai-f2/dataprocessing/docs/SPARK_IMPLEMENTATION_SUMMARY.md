# Production Spark Infrastructure Implementation

I have implemented a robust, modular, and production-grade Spark infrastructure as requested. The implementation strictly adheres to the layered architecture you specified.

## 🏗️ Components Created

### 1. Configuration Layer (`libs/common/config/engine/`)
*   **`spark_config.py`**: A strictly typed `SparkConfig` dataclass that defines all necessary parameters for Spark sessions, including Delta Lake, Kafka, and S3A support.
*   **`spark_config.yml`**: A template YAML configuration file (currently empty placeholder, you should populate it).

### 2. Builder Layer (`libs/common/engine/implementations/spark/spark_session_builder.py`)
*   **`SparkSessionFactory`**: This is the core logic. It handles:
    *   **Dependency Injection**: Automatically injects Maven coordinates for Delta Lake, Kafka, and Hadoop-AWS based on configuration.
    *   **Delta Integration**: Configures `spark.sql.extensions` and `spark.sql.catalog.spark_catalog` required for Delta Lake.
    *   **S3A Support**: Configures Hadoop-AWS settings (`fs.s3a.impl`, endpoint, access keys) to work with any S3-compatible storage (AWS, MinIO, Ceph).
    *   **Lazy Initialization**: Uses a singleton pattern to reuse the Spark Session across the application lifecycle.

### 3. Engine Layer (`libs/common/engine/implementations/spark/spark_engine.py`)
*   **`SparkEngine`**: Implements the `IDataEngine` interface.
    *   **Lifecycle Management**: Handles `initialize()` and `stop()` cleanly.
    *   **Abstraction**: Provides generic `read()` and `write()` methods that abstract away format specifics (Parquet, Delta, Kafka).
    *   **Streaming Support**: Seamlessly handles both batch and structured streaming workloads.

### 4. Utility Layer (`libs/common/core/utils/config_loader.py`)
*   **`ConfigLoader`**: A utility to load and parse YAML configuration files.

## 🚀 How to Use

### 1. Configure Spark (YAML)
Create or update `libs/common/config/engine/spark_config.yml` with your environment settings:

```yaml
app_name: "production-pipeline"
master: "local[*]"  # Or "spark://master:7077" or "k8s://..."
enable_delta: true
enable_kafka: true
enable_s3a: true

s3:
  endpoint: "http://minio:9000"
  access_key: "minioadmin"
  secret_key: "minioadmin"
  path_style: true

spark_conf:
  "spark.executor.memory": "4g"
  "spark.sql.shuffle.partitions": "200"
```

### 2. Initialize Engine in Code

```python
from common.engine.implementations.spark.spark_engine import SparkEngine

# Initialize the engine (lazy)
engine = SparkEngine(config_path="path/to/spark_config.yml")
engine.initialize()

# Read from Kafka (Streaming)
df = engine.read("kafka", {
    "streaming": True,
    "options": {
        "kafka.bootstrap.servers": "localhost:9092",
        "subscribe": "topic1"
    }
})

# Process & Write to Delta Lake
engine.write(df, "delta", {
    "path": "s3a://bucket/data",
    "checkpoint_location": "s3a://bucket/checkpoints",
    "mode": "append"
})

# Stop Engine
engine.stop()
```

## ✅ Key Architectural Decisions

1.  **Strict Typing**: We use `dataclasses` for configuration to catch errors early.
2.  **Externalized Config**: All infrastructure settings (endpoints, keys, tuning) are moved to YAML/Env vars, keeping code clean.
3.  **Dependency Management**: We use `spark.jars.packages` to handle dependencies dynamically, avoiding "missing JAR" hell.
4.  **Interface Compliance**: The engine strictly implements `IDataEngine`, making it swappable with Ray or Flink in the future.
