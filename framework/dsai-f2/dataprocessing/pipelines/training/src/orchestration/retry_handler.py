import time
import json
from src.utils.logger import Logger

def execute_with_resilience(worker_func, data, retries, delay):
    """
    Executes business logic on a single row/record with a retry mechanism.
    If all retries fail, it returns a structured error for DLQ processing.
    """
    attempt = 0
    last_exception = None

    while attempt < retries:
        try:
            # Business Logic Execution
            return {"status": "SUCCESS", "output": worker_func(data), "error": None}
        except Exception as e:
            attempt += 1
            last_exception = str(e)
            Logger.error(f"Execution failed on attempt {attempt}/{retries}. Error: {last_exception}")
            if attempt < retries:
                time.sleep(delay)
    
    # After exhausting all retries, return failure signature for DLQ
    return {
        "status": "FAILED", 
        "output": None, 
        "error": last_exception,
        "original_data": str(data)
    }