from typing import Any, Dict, Optional
import logging
from pyspark.sql import DataFrame
import pyspark.sql.functions as F
import os

from common.core.interfaces.base_engine import IDataEngine
from common.config.engine.spark_config import SparkConfig, S3Config
from common.engine.implementations.spark.spark_session_builder import SparkSessionFactory
from common.core.utils.config_loader import ConfigLoader

logger = logging.getLogger(__name__)

class SparkEngine(IDataEngine):
    """
    Production-grade Spark Engine implementation using Delta Lake and Structured Streaming.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the engine with optional configuration path.
        Does NOT start Spark immediately (lazy initialization).
        """
        self.config_path = config_path
        self._session = None
        self._config: Optional[SparkConfig] = None
        
    def initialize(self) -> None:
        """
        Start the Spark Session with all configured extensions (Delta, S3A, etc).
        Resolves config_path relative to the 'common/' directory if not absolute.

        Config Priority:
            1. YAML maven_coordinates  → explicit versions from YAML
            2. YAML enable_* flags     → toggle which packages to include
            3. SparkConfig defaults    → fallback if YAML has no maven_coordinates
        """
        logger.info("Initializing Spark Engine...")

        # ── 1. Resolve config_path to absolute if needed ──────────────────────
        # spark_engine.py lives at: common/engine/implementations/spark/spark_engine.py
        # Go up 4 levels → common/engine/implementations/spark/ → .../spark/
        #               → .../implementations/ → .../engine/ → common/
        if self.config_path and not os.path.isabs(self.config_path):
            engine_file_dir = os.path.dirname(os.path.abspath(__file__))
            common_dir = os.path.abspath(os.path.join(engine_file_dir, "../../../.."))
            self.config_path = os.path.join(common_dir, self.config_path)
            logger.info(f"Relative path resolved to: {self.config_path}")

        # If no path passed, auto-resolve to standard location
        if not self.config_path:
            engine_file_dir = os.path.dirname(os.path.abspath(__file__))
            common_dir = os.path.abspath(os.path.join(engine_file_dir, "../../../.."))
            default_config_path = os.path.join(common_dir, "config", "engine", "spark_config.yml")

            if os.path.exists(default_config_path):
                self.config_path = default_config_path
                logger.info(f"No config_path provided — auto-resolved to: {self.config_path}")
            else:
                logger.warning(
                    f"No config_path provided and default not found at: {default_config_path}\n"
                    f"  Falling back to SparkConfig hardcoded defaults."
                )

        logger.info(f"Final config_path: {self.config_path}")
        logger.info(f"Config file exists: {os.path.exists(self.config_path) if self.config_path else 'N/A'}")

        # ── 2. Load Configuration (YAML → SparkConfig Object) ─────────────────
        if self.config_path:
            if not os.path.exists(self.config_path):
                raise FileNotFoundError(
                    f"Spark config file not found: {self.config_path}\n"
                    f"  CWD: {os.getcwd()}\n"
                    f"  Hint: Pass an absolute path or a path relative to common/"
                )

            raw_config = ConfigLoader.load_yaml(self.config_path)
            logger.info(f"Loaded raw config keys: {list(raw_config.keys())}")

            # Support both flat and nested 'spark:' structure
            spark_config = raw_config.get("spark", raw_config)

            # Parse S3 sub-config if present
            # In initialize() when building SparkConfig:
            s3_conf = (
                S3Config(**spark_config.get("s3", {}))
                if "s3" in spark_config
                else S3Config.from_env()   # ← fallback to env vars
                if spark_config.get("enable_s3a", True)
                else None
            )

            # ── Merge maven_coordinates: YAML overrides code defaults ─────────
            # Supports partial overrides — only specify what you want to change
            # Example YAML:
            #   maven_coordinates:
            #     delta: "io.delta:delta-spark_2.12:3.1.0"   ← overrides code default
            #     kafka: "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0"
            merged_maven_coordinates = {
                # Start with code-level fallbacks (always safe to run)
                **SparkConfig().maven_coordinates,
                # Override with YAML values (partial overrides supported)
                **spark_config.get("maven_coordinates", {})
            }

            self._config = SparkConfig(
                app_name=spark_config.get("app_name", "dsai-spark-app"),
                master=spark_config.get("master", "local[*]"),
                enable_delta=spark_config.get("enable_delta", True),
                enable_kafka=spark_config.get("enable_kafka", True),
                enable_s3a=spark_config.get("enable_s3a", True),
                enable_mysql=spark_config.get("enable_mysql", True),
                s3_config=s3_conf,
                # YAML maven_coordinates merged over code defaults
                maven_coordinates=merged_maven_coordinates,
                # extra_configs: support both 'configs' (new) and 'spark_conf' (legacy)
                extra_configs=spark_config.get("configs", spark_config.get("spark_conf", {}))
            )

            logger.info(
                f"SparkConfig loaded → \n"
                f"  app_name : {self._config.app_name}\n"
                f"  master   : {self._config.master}\n"
                f"  delta    : {self._config.enable_delta} ({self._config.maven_coordinates.get('delta')})\n"
                f"  kafka    : {self._config.enable_kafka} ({self._config.maven_coordinates.get('kafka')})\n"
                f"  s3a      : {self._config.enable_s3a}  ({self._config.maven_coordinates.get('aws_bundle')})\n"
                f"  mysql    : {self._config.enable_mysql} ({self._config.maven_coordinates.get('mysql')})\n"
                f"  packages : {self._config.build_packages()}\n"
                f"  extra_configs keys: {list(self._config.extra_configs.keys())}"
            )

        else:
            # ── Full fallback: no YAML found anywhere ──────────────────────────
            logger.warning(
                "No config_path provided and no default found — "
                "using SparkConfig hardcoded defaults. "
                "Pass config_path to SparkEngine() or place spark_config.yml "
                "at common/config/engine/spark_config.yml"
            )
            self._config = SparkConfig()

        # ── 3. Delegate session creation to factory ────────────────────────────
        self._session = SparkSessionFactory.get_session(self._config)
        logger.info(f"Spark Engine ready — version: {self._session.version}")
        
    def stop(self) -> None:
        if self._session:
            self._session.stop()
            self._session = None
            logger.info("Spark Engine Stopped")

    def request_resources(self, config: Dict[str, Any]) -> None:
        """
        Dynamic Allocation Hook (YARN/K8s specific).
        For local/standalone, this might be a no-op or log message.
        """
        # Example: Request more executors via Spark Context if dynamic allocation is manual
        # self._session.sparkContext.requestExecutors(num_executors)
        logger.info(f"Resource request received: {config} (Not fully implemented for local mode)")

    def read(self, source_type: str, source_config: Dict[str, Any]) -> DataFrame:
        """
        Generic read method supporting Batch and Stream.
        """
        if not self._session:
            self.initialize()
            
        reader = self._session.read
        
        if source_config.get("streaming", False):
            reader = self._session.readStream
            
        format_type = source_config.get("format", "parquet")
        options = source_config.get("options", {})
        
        if source_type == "delta":
            format_type = "delta"
        elif source_type == "kafka":
            format_type = "kafka"
            
        logger.info(f"Reading from {source_type} ({format_type})")
        df = reader.format(format_type).options(**options).load(source_config.get("path"))
        return df
    
    def write(self, data: DataFrame, target_type: str, target_config: Dict[str, Any]) -> None:
        """
        Generic write method supporting Batch and Stream (Delta/Kafka/Parquet).
        """
        if not self._session:
            self.initialize()
            
        mode = target_config.get("mode", "append")
        format_type = target_config.get("format", "parquet")
        options = target_config.get("options", {})
        path = target_config.get("path")
        
        writer = data.write
        
        if data.isStreaming:
            writer = data.writeStream
            # Streaming specific options
            checkpoint = target_config.get("checkpoint_location")
            if checkpoint:
                writer = writer.option("checkpointLocation", checkpoint)
            
            trigger = target_config.get("trigger", {"processingTime": "5 seconds"})
            writer = writer.trigger(**trigger)
        else:
            writer = writer.mode(mode)
            
        if target_type == "delta":
            format_type = "delta"
        elif target_type == "kafka":
            format_type = "kafka"
            
        logger.info(f"Writing to {target_type} ({format_type}) at {path}")
        
        if path:
            writer.format(format_type).options(**options).save(path)
        else:
            # For table-based writes (saveAsTable)
            table_name = target_config.get("table_name")
            if table_name:
                writer.format(format_type).options(**options).saveAsTable(table_name)
    
    def execute_sql(self, query: str) -> DataFrame:
        if not self._session:
            self.initialize()
        return self._session.sql(query)
