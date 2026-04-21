"""
Module for handling retries of failed operations with Exponential Backoff.
"""
import time
import functools
from typing import Callable, Any
from ..utils.logger import get_logger

logger = get_logger("RetryHandler")

class RetryHandler:
    """
    Provides methods to retry operations with exponential backoff.
    """
    
    def __init__(self, max_attempts: int = 3, backoff_seconds: int = 5):
        self.max_attempts = max_attempts
        self.backoff_seconds = backoff_seconds

    def execute_with_retry(self, func: Callable, *args, **kwargs) -> Any:
        """
        Executes a function and retries on failure using exponential backoff.
        This is a direct wrapper useful for dynamic stage execution.
        """
        attempts = 0
        while attempts < self.max_attempts:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                attempts += 1
                if attempts >= self.max_attempts:
                    logger.error(f"❌ Max attempts ({self.max_attempts}) reached. Operation failed.")
                    raise e
                
                # Exponential backoff: 5s, 10s, 20s...
                sleep_time = self.backoff_seconds * (2 ** (attempts - 1))
                logger.warning(
                    f"⚠️ Attempt {attempts}/{self.max_attempts} failed: {str(e)}. "
                    f"Retrying in {sleep_time}s..."
                )
                time.sleep(sleep_time)

    def retry_decorator(self, func: Callable) -> Callable:
        """
        Decorator version of the retry logic. 
        Use this for static methods or standalone functions.
        """
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return self.execute_with_retry(func, *args, **kwargs)
        return wrapper