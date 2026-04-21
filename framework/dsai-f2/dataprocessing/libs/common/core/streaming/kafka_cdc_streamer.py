"""
Kafka CDC Streamer
------------------
Spark Structured Streaming handler for real-time CDC ingestion.
Database-agnostic, config-driven implementation.
"""

from typing import Dict, Any, Optional
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import from_json, col, struct, to_json
from pyspark.sql.types import StructType, StructField, StringType, LongType, MapType
import logging

from common.core.interfaces.base_connector import IBaseConnector
from common.core.interfaces.job_context import JobContext
from common.core.streaming.cdc_event_parser import CdcEventParser, CdcOperation

logger = logging.getLogger(__name__)


class KafkaCdcStreamer(IBaseConnector):
    """
    Spark Structured Streaming handler for Kafka CDC events.
    
    Features:
    - Database-agnostic (works with any Debezium connector)
    - Config-driven (no hardcoded values)
    - Supports filtering by operation type and table
    - Pluggable processing logic
    - Automatic checkpointing
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize CDC streamer with configuration.
        """
        self.config = config
        self.spark: Optional[SparkSession] = None
        self.parser = CdcEventParser(strict_mode=False)
        self._stream_query = None
        self.status = "DISCONNECTED" # Adhering to Base Connection status concept, but strict string here for simplicity or Enum
    
    def get_connection(self) -> Any:
        """Return the active streaming query"""
        return self._stream_query
    
    def validate_source(self) -> bool:
        """Validate Kafka connection and topic availability"""
        try:
            # Basic config validation
            kafka_config = self.config.get("kafka", {})
            if not kafka_config.get("bootstrap_servers"):
                logger.error("Missing kafka.bootstrap_servers in config")
                return False
            
            if not kafka_config.get("topics"):
                logger.error("Missing kafka.topics in config")
                return False
            
            return True
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return False

    # Implement abstract methods from IBaseConnector
    def connect(self) -> Any:
        """
        Not directly used in Spark Streaming context as 'connect' is implicit in 'start',
        but required by interface.
        """
        self.status = "CONNECTED"
        return self

    def disconnect(self) -> None:
        self.stop_stream()
        self.status = "DISCONNECTED"

    def close(self) -> None:
        self.disconnect()

    def read(self, context: JobContext, **kwargs) -> DataFrame:
        """
        Read CDC events from Kafka as a streaming DataFrame.
        
        Args:
            context: Job execution context
            **kwargs: Additional Spark read options
            
        Returns:
            Streaming DataFrame with parsed CDC events
        """
        spark = kwargs.get("spark")
        if not spark:
            raise ValueError("SparkSession required for streaming")
        
        self.spark = spark
        
        kafka_config = self.config.get("kafka", {})
        
        logger.info(f"{context.get_log_prefix()} Starting Kafka CDC stream")
        logger.info(f"Topics: {kafka_config.get('topics')}")
        
        # Read from Kafka
        kafka_df = (
            spark
            .readStream
            .format("kafka")
            .option("kafka.bootstrap.servers", kafka_config["bootstrap_servers"])
            .option("subscribe", ",".join(kafka_config["topics"]))
            .option("startingOffsets", kafka_config.get("starting_offsets", "latest"))
            .option("failOnDataLoss", "false")
            .load()
        )
        
        # Parse JSON value
        # Debezium events are in the 'value' column as JSON
        parsed_df = kafka_df.selectExpr(
            "CAST(key AS STRING) as kafka_key",
            "CAST(value AS STRING) as kafka_value",
            "topic",
            "partition",
            "offset",
            "timestamp as kafka_timestamp"
        )
        
        # Define Debezium event schema
        debezium_schema = StructType([
            StructField("payload", StructType([
                StructField("op", StringType(), True),
                StructField("before", MapType(StringType(), StringType()), True),
                StructField("after", MapType(StringType(), StringType()), True),
                StructField("source", MapType(StringType(), StringType()), True),
                StructField("ts_ms", LongType(), True)
            ]), True)
        ])
        
        # Parse JSON
        cdc_df = parsed_df.withColumn(
            "cdc_event",
            from_json(col("kafka_value"), debezium_schema)
        )
        
        # Extract CDC fields
        cdc_df = cdc_df.select(
            col("kafka_key"),
            col("topic"),
            col("partition"),
            col("offset"),
            col("kafka_timestamp"),
            col("cdc_event.payload.op").alias("operation"),
            col("cdc_event.payload.before").alias("before"),
            col("cdc_event.payload.after").alias("after"),
            col("cdc_event.payload.source").alias("source"),
            col("cdc_event.payload.ts_ms").alias("event_timestamp_ms")
        )
        
        # Apply filters if configured
        processing_config = self.config.get("processing", {})
        
        # Filter by operation type
        if "filter_operations" in processing_config:
            allowed_ops = processing_config["filter_operations"]
            cdc_df = cdc_df.filter(col("operation").isin(allowed_ops))
            logger.info(f"Filtering operations: {allowed_ops}")
        
        # Filter by table (extract from source metadata)
        if "filter_tables" in processing_config:
            allowed_tables = processing_config["filter_tables"]
            cdc_df = cdc_df.filter(col("source.table").isin(allowed_tables))
            logger.info(f"Filtering tables: {allowed_tables}")
        
        return cdc_df
    
    def write(self, data: DataFrame, context: JobContext, **kwargs) -> None:
        """
        Write CDC events to configured sink with checkpointing.
        
        Args:
            data: Streaming DataFrame to write
            context: Job execution context
            **kwargs: Additional options
        """
        output_config = self.config.get("output", {})
        processing_config = self.config.get("processing", {})
        
        output_mode = output_config.get("mode", "append")
        output_format = output_config.get("format", "console")
        checkpoint_location = processing_config.get("checkpoint_location")
        
        if not checkpoint_location:
            raise ValueError("checkpoint_location is required for streaming")
        
        logger.info(f"{context.get_log_prefix()} Writing CDC stream")
        logger.info(f"Output mode: {output_mode}, format: {output_format}")
        
        # Build streaming query
        query_builder = (
            data
            .writeStream
            .outputMode(output_mode)
            .option("checkpointLocation", checkpoint_location)
        )
        
        # Configure sink based on format
        if output_format == "console":
            query_builder = query_builder.format("console").option("truncate", "false")
        
        elif output_format == "delta":
            output_path = output_config.get("path")
            if not output_path:
                raise ValueError("output.path required for delta format")
            query_builder = query_builder.format("delta").option("path", output_path)
        
        elif output_format == "parquet":
            output_path = output_config.get("path")
            if not output_path:
                raise ValueError("output.path required for parquet format")
            query_builder = query_builder.format("parquet").option("path", output_path)
        
        elif output_format == "kafka":
            kafka_output = output_config.get("kafka", {})
            query_builder = (
                query_builder
                .format("kafka")
                .option("kafka.bootstrap.servers", kafka_output["bootstrap_servers"])
                .option("topic", kafka_output["topic"])
            )
            # Kafka requires 'value' column - convert to JSON
            data = data.select(to_json(struct("*")).alias("value"))
        
        else:
            raise ValueError(f"Unsupported output format: {output_format}")
        
        # Start the streaming query
        self._stream_query = query_builder.start()
        
        logger.info(f"Streaming query started: {self._stream_query.id}")
        logger.info(f"Status: {self._stream_query.status}")
    
    def start_stream(
        self, 
        context: JobContext, 
        spark: SparkSession,
        await_termination: bool = False
    ) -> Any:
        """
        Convenience method to read and write in one call.
        """
        # Read from Kafka
        cdc_df = self.read(context, spark=spark)
        
        # Write to sink
        self.write(cdc_df, context)
        
        # Optionally wait for termination
        if await_termination:
            self._stream_query.awaitTermination()
        
        return self._stream_query
    
    def stop_stream(self) -> None:
        """Stop the streaming query gracefully"""
        if self._stream_query and self._stream_query.isActive:
            logger.info(f"Stopping streaming query: {self._stream_query.id}")
            self._stream_query.stop()
