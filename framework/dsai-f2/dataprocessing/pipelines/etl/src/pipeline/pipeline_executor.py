"""
Executor to run the pipeline stages in sequence with Retry support and DataFrame safety.
"""
from typing import List, Any
from pyspark.sql import DataFrame
from ..utils.logger import get_logger
from ..orchestration.retry_handler import RetryHandler

logger = get_logger("PipelineExecutor")

class PipelineExecutor:
    def __init__(self, runtime_context, execution_tracker):
        self.runtime_context = runtime_context
        self.execution_tracker = execution_tracker
        
        # Pulling retry config from the merged YAML
        retry_config = runtime_context.config.get("retry", {})
        self.retry_handler = RetryHandler(
            max_attempts=retry_config.get("max_attempts", 3),
            backoff_seconds=retry_config.get("backoff_seconds", 5)
        )

    def execute(self, stages: List[Any]):
        """
        Executes stages in order, passing the DataFrame from one to the next.
        """
        current_df: DataFrame = None
        
        logger.info(f"🚀 Starting execution of {len(stages)} stages.")

        for stage_instance in stages:
            # Class name for logging (e.g., NullHandlerStage)
            stage_name = stage_instance.__class__.__name__
            
            try:
                logger.info(f"▶️ Executing Stage: {stage_name}")
                self.execution_tracker.start_stage(stage_name)
                
                # 1. Define the execution logic for the retry wrapper
                def run_logic():
                    # every stage will execute its logic
                    return stage_instance.execute(current_df)

                # 2. Execute with Retry Logic
                # if any network or temporary issue occurs then auto-retry
                new_df = self.retry_handler.execute_with_retry(run_logic)
                
                # 3. Safety Check: DataFrame Handover
                # Ingestion stage pehla DF banayega, baaki stages use update karenge.
                # Agar koi stage (like Audit/Logging) DF return nahi karta, 
                # toh hum purana DF hi aage bhejenge taaki flow na toote.
                if new_df is not None:
                    current_df = new_df
                
                # 4. Track success
                self.execution_tracker.end_stage(stage_name, status="SUCCESS")
                
            except Exception as e:
                logger.error(f"❌ Critical Failure in Stage {stage_name}: {str(e)}")
                self.execution_tracker.end_stage(stage_name, status="FAILED", error=str(e))
                # Stop the whole pipeline if a stage fails after all retries
                raise e

        logger.info("✅ Pipeline execution completed successfully.")
        return current_df