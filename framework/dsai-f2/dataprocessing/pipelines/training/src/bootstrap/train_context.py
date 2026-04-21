from src.utils.spark_builder import SparkBuilder
from src.utils.logger import Logger

class TrainContext:
    def __init__(self, config):
        self.config = config
        
        # Global Settings
        self.env = config.get("env", "dev")
        self.job_name = config.get("job_name")
        
        # Spark Initialization using Master Config
        self.spark = SparkBuilder.get_session(config)
        
        # MLflow / Tracking Settings
        self.tracking_uri = config.get("mlflow_tracking_uri")
        self.experiment_name = config.get("experiment_name", "default_experiment")
        
        # Retry Strategy (Job level overrides Env level)
        retry_cfg = config.get("job_retry") or config.get("global_retry") or {}
        self.max_retries = retry_cfg.get("max_retries", 3)
        self.retry_delay = retry_cfg.get("delay_seconds", 10)
        
        # State Placeholders (Shared across Stages)
        self.active_model = None
        self.latest_metrics = {}
        self.train_data = None
        self.test_data = None
        
        Logger.info(f"Context initialized for {self.job_name} with {self.max_retries} retries.")