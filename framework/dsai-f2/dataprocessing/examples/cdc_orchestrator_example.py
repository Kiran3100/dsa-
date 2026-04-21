"""
CDC Streaming Orchestrator Example
-----------------------------------
Demonstrates running multiple CDC streams simultaneously.
"""

import logging
import signal
import sys
from core.streaming.stream_orchestrator import StreamOrchestrator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    logger.info("Received interrupt signal, shutting down...")
    if 'orchestrator' in globals():
        orchestrator.shutdown()
    sys.exit(0)


def main():
    """
    Run multiple CDC streams using the orchestrator.
    """
    global orchestrator
    
    # Register signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    
    logger.info("=== CDC Stream Orchestrator ===")
    
    # 1. Initialize orchestrator with configuration
    orchestrator = StreamOrchestrator(
        config_path="config/multi_source_cdc_config.yml"
    )
    
    # 2. Initialize Spark session
    spark = orchestrator.initialize_spark(app_name="Multi-Source-CDC-Streaming")
    logger.info(f"Spark UI: http://localhost:4040")
    
    # 3. Register all sources from config
    orchestrator.register_sources()
    logger.info(f"Registered {len(orchestrator.streamers)} sources")
    
    # 4. Start all streams
    queries = orchestrator.start_all_streams(await_termination=False)
    logger.info(f"Started {len(queries)} streams")
    
    # 5. Monitor streams
    logger.info("\n=== Stream Status ===")
    for source_name, status in orchestrator.get_all_stream_status().items():
        logger.info(f"{source_name}: Active={status['is_active']}, ID={status['id']}")
    
    # 6. Wait for termination
    logger.info("\nStreams running. Press Ctrl+C to stop...")
    spark.streams.awaitAnyTermination()


def example_single_stream():
    """
    Example: Start a single CDC stream.
    """
    orchestrator = StreamOrchestrator(
        config_path="config/multi_source_cdc_config.yml"
    )
    
    spark = orchestrator.initialize_spark()
    orchestrator.register_sources()
    
    # Start only MySQL inventory stream
    query = orchestrator.start_stream("mysql_inventory", await_termination=True)
    
    logger.info(f"Stream started: {query.id}")


def example_with_monitoring():
    """
    Example: Monitor stream progress.
    """
    import time
    
    orchestrator = StreamOrchestrator(
        config_path="config/multi_source_cdc_config.yml"
    )
    
    spark = orchestrator.initialize_spark()
    orchestrator.register_sources()
    orchestrator.start_all_streams(await_termination=False)
    
    # Monitor loop
    try:
        while True:
            time.sleep(10)  # Check every 10 seconds
            
            logger.info("\n=== Stream Progress ===")
            for source_name, status in orchestrator.get_all_stream_status().items():
                if status and status['last_progress']:
                    progress = status['last_progress']
                    logger.info(f"{source_name}:")
                    logger.info(f"  Batch: {progress.get('batchId', 'N/A')}")
                    logger.info(f"  Input Rows: {progress.get('numInputRows', 0)}")
                    logger.info(f"  Processing Rate: {progress.get('processedRowsPerSecond', 0):.2f} rows/sec")
    
    except KeyboardInterrupt:
        logger.info("Stopping streams...")
        orchestrator.shutdown()


if __name__ == "__main__":
    # Run the main orchestrator
    main()
    
    # Or run single stream example
    # example_single_stream()
    
    # Or run with monitoring
    # example_with_monitoring()
