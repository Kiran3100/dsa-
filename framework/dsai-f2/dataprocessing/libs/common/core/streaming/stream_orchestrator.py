"""
Stream Orchestrator
-------------------
Manages multiple CDC streams and coordinates their execution.
Implements the orchestration layer for the streaming framework.
"""

from typing import Dict, Any, List, Optional
from pyspark.sql import SparkSession
import logging
import yaml

from common.core.streaming.kafka_cdc_streamer import KafkaCdcStreamer
from common.core.interfaces.job_context import JobContext

logger = logging.getLogger(__name__)


class StreamOrchestrator:
    """
    Orchestrates multiple CDC streams from different sources.
    
    Responsibilities:
    - Load and validate streaming configurations
    - Create and manage multiple stream handlers
    - Coordinate stream lifecycle (start/stop)
    - Monitor stream health
    """
    
    def __init__(self, config_path: Optional[str] = None, config: Optional[Dict[str, Any]] = None):
        """
        Initialize orchestrator with configuration.
        
        Args:
            config_path: Path to YAML configuration file
            config: Configuration dictionary (alternative to config_path)
        """
        if config_path:
            with open(config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
        elif config:
            self.config = config
        else:
            raise ValueError("Either config_path or config must be provided")
        
        self.spark: Optional[SparkSession] = None
        self.streamers: Dict[str, KafkaCdcStreamer] = {}
        self.queries: Dict[str, Any] = {}
        
        logger.info("StreamOrchestrator initialized")
    
    def initialize_spark(self, app_name: str = "CDC-Stream-Orchestrator") -> SparkSession:
        """
        Initialize Spark session with required configurations.
        
        Args:
            app_name: Spark application name
            
        Returns:
            Configured SparkSession
        """
        spark_config = self.config.get("spark", {})
        
        builder = (
            SparkSession.builder
            .appName(app_name)
        )
        
        # Apply Spark configurations
        for key, value in spark_config.items():
            builder = builder.config(key, value)
        
        # Default configurations for CDC streaming
        builder = (
            builder
            .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
            .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
            .config("spark.sql.streaming.checkpointLocation.deleteOnStop", "false")
        )
        
        self.spark = builder.getOrCreate()
        
        # Set log level
        log_level = spark_config.get("log_level", "WARN")
        self.spark.sparkContext.setLogLevel(log_level)
        
        logger.info(f"Spark session initialized: {self.spark.sparkContext.applicationId}")
        
        return self.spark
    
    def register_sources(self) -> None:
        """
        Register all CDC sources from configuration.
        Creates a KafkaCdcStreamer for each configured source.
        """
        sources = self.config.get("sources", [])
        
        if not sources:
            logger.warning("No sources configured")
            return
        
        for source_config in sources:
            source_name = source_config.get("name")
            if not source_name:
                logger.error("Source missing 'name' field, skipping")
                continue
            
            try:
                # Create streamer for this source
                streamer = KafkaCdcStreamer(source_config)
                
                # Validate configuration
                if not streamer.validate_source():
                    logger.error(f"Validation failed for source: {source_name}")
                    continue
                
                self.streamers[source_name] = streamer
                logger.info(f"Registered source: {source_name}")
                
            except Exception as e:
                logger.error(f"Failed to register source {source_name}: {e}")
    
    def start_stream(self, source_name: str, await_termination: bool = False) -> Any:
        """
        Start a specific CDC stream.
        
        Args:
            source_name: Name of the source to start
            await_termination: If True, block until stream terminates
            
        Returns:
            StreamingQuery object
        """
        if not self.spark:
            raise RuntimeError("Spark session not initialized. Call initialize_spark() first")
        
        streamer = self.streamers.get(source_name)
        if not streamer:
            raise ValueError(f"Source not found: {source_name}")
        
        # Create job context for this stream
        context = JobContext(
            job_id=f"cdc-stream-{source_name}",
            batch_id="streaming",
            domain_id=self.config.get("domain_id", "default"),
            source_id=source_name,
            job_type="streaming",
            source_type="kafka",
            engine_type="spark"
        )
        
        logger.info(f"Starting stream: {source_name}")
        
        query = streamer.start_stream(
            context=context,
            spark=self.spark,
            await_termination=await_termination
        )
        
        self.queries[source_name] = query
        
        return query
    
    def start_all_streams(self, await_termination: bool = False) -> Dict[str, Any]:
        """
        Start all registered CDC streams.
        
        Args:
            await_termination: If True, block until any stream terminates
            
        Returns:
            Dictionary of source_name -> StreamingQuery
        """
        if not self.streamers:
            logger.warning("No sources registered")
            return {}
        
        logger.info(f"Starting {len(self.streamers)} streams...")
        
        for source_name in self.streamers.keys():
            try:
                self.start_stream(source_name, await_termination=False)
            except Exception as e:
                logger.error(f"Failed to start stream {source_name}: {e}")
        
        logger.info(f"Started {len(self.queries)} streams successfully")
        
        # If await_termination, wait for any stream to terminate
        if await_termination and self.spark:
            logger.info("Waiting for streams to terminate...")
            self.spark.streams.awaitAnyTermination()
        
        return self.queries
    
    def stop_stream(self, source_name: str) -> None:
        """
        Stop a specific CDC stream.
        
        Args:
            source_name: Name of the source to stop
        """
        streamer = self.streamers.get(source_name)
        if streamer:
            streamer.stop_stream()
            logger.info(f"Stopped stream: {source_name}")
            
            if source_name in self.queries:
                del self.queries[source_name]
    
    def stop_all_streams(self) -> None:
        """Stop all running CDC streams."""
        logger.info("Stopping all streams...")
        
        for source_name in list(self.queries.keys()):
            try:
                self.stop_stream(source_name)
            except Exception as e:
                logger.error(f"Error stopping stream {source_name}: {e}")
        
        logger.info("All streams stopped")
    
    def get_stream_status(self, source_name: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a specific stream.
        
        Args:
            source_name: Name of the source
            
        Returns:
            Status dictionary or None if stream not found
        """
        query = self.queries.get(source_name)
        if not query:
            return None
        
        return {
            "id": query.id,
            "name": query.name,
            "is_active": query.isActive,
            "status": query.status,
            "last_progress": query.lastProgress
        }
    
    def get_all_stream_status(self) -> Dict[str, Dict[str, Any]]:
        """
        Get status of all streams.
        
        Returns:
            Dictionary of source_name -> status
        """
        status = {}
        for source_name in self.queries.keys():
            status[source_name] = self.get_stream_status(source_name)
        
        return status
    
    def shutdown(self) -> None:
        """Gracefully shutdown the orchestrator."""
        logger.info("Shutting down StreamOrchestrator...")
        
        # Stop all streams
        self.stop_all_streams()
        
        # Stop Spark session
        if self.spark:
            self.spark.stop()
            logger.info("Spark session stopped")
        
        logger.info("StreamOrchestrator shutdown complete")
