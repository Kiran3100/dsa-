from pyspark.sql.functions import udf, col
from pyspark.sql.types import StringType, StructType, StructField
import json
from src.orchestration.retry_handler import execute_with_resilience
from src.utils.logger import Logger

class TrainExecutor:
    def __init__(self, context):
        self.context = context

    def business_logic_processor(self, row_data):
        """
        PLACEHOLDER FOR BUSINESS LOGIC:
        Example: Complex feature vector calculation or external model inference.
        """
        # Example Logic: If price is negative, raise error to trigger retry/DLQ
        if row_data is None:
            raise ValueError("Null record encountered")
        return f"processed_{row_data}"

    def run_resilient_pipeline(self, df, input_column="features"):
        # 1. Extract configurations from Context (loaded from YAMLs)
        retries = self.context.config.get("job_retry", {}).get("max_retries", 3)
        delay = self.context.config.get("job_retry", {}).get("delay_seconds", 5)
        dlq_path = self.context.config.get("dlq_path")

        # 2. Define the Spark UDF wrapper
        def spark_wrapper(column_data):
            # Calls the resilience handler for this specific row
            result = execute_with_resilience(
                self.business_logic_processor, 
                column_data, 
                retries, 
                delay
            )
            return json.dumps(result)

        process_udf = udf(spark_wrapper, StringType())

        # 3. Apply Transformation
        Logger.info("Starting resilient row-level transformation...")
        processed_df = df.withColumn("execution_result", process_udf(col(input_column)))
        
        # Parse the JSON result to separate success and failure
        # For simplicity in this example, we filter by string content
        success_df = processed_df.filter("execution_result LIKE '%SUCCESS%'")
        failed_df = processed_df.filter("execution_result LIKE '%FAILED%'")

        # 4. Handle DLQ (Dead Letter Queue)
        if failed_df.count() > 0:
            Logger.warning(f"Total failures detected. Routing to DLQ: {dlq_path}")
            failed_df.select("execution_result") \
                .write.format("delta") \
                .mode("append") \
                .save(dlq_path)

        # 5. Continue Pipeline with valid records
        Logger.info(f"Successfully processed records. Moving to next stage.")
        return success_df