import time
from functools import wraps
from src.utils.logger import Logger

class RetryHandler:
    """
    Handles retries dynamically based on YAML configuration.
    Supports Exponential Backoff and DLQ handover.
    """

    @staticmethod
    def with_retry(default_retries=3, default_backoff=2):
        """
        Dynamic decorator. It tries to fetch 'max_retries' from the 
        instance's self.params or self.error_policy.
        """
        def decorator(func):
            @wraps(func)
            def wrapper(instance, *args, **kwargs):
                # 1. Dynamically fetch retry count from YAML params if available
                # Logic: check instance.error_policy or instance.params
                max_retries = getattr(instance, 'error_policy', {}).get('max_retries', default_retries)
                backoff_sec = getattr(instance, 'error_policy', {}).get('backoff', default_backoff)
                
                retries = 0
                while retries < max_retries:
                    try:
                        return func(instance, *args, **kwargs)
                    except Exception as e:
                        retries += 1
                        # Exponential backoff: 2s, 4s, 8s...
                        wait = backoff_sec * (2 ** (retries - 1)) 
                        
                        Logger.warning(
                            f"[{instance.name}] Attempt {retries}/{max_retries} failed. "
                            f"Retrying in {wait}s... Error: {str(e)}"
                        )
                        
                        time.sleep(wait)
                        
                        if retries == max_retries:
                            Logger.error(
                                f"[{instance.name}] Failed after {max_retries} attempts. "
                                f"Triggering DLQ/Skip Logic."
                            )
                            # This 'raise' will be caught by the BaseStage 
                            # to decide if we stop the job or skip the record.
                            raise e
                return None
            return wrapper
        return decorator