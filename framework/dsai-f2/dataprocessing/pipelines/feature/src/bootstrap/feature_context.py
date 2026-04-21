from datetime import datetime
from src.utils.logger import Logger
from src.bootstrap.feature_config_loader import FeatureConfigLoader


class FeatureContext:
    """
    Central Runtime Context for Feature Engineering Jobs.

    Holds:
        - Job name
        - Environment
        - Processing date
        - Loaded configuration
        - Spark session
        - Runtime metadata
    """

    def __init__(self, job_name: str, env: str = "dev", process_date: str = None):
        self.job_name = job_name
        self.env = env
        self.process_date = process_date
        self.spark = None
        self.start_time = datetime.utcnow()

        Logger.info(
            f"Initializing FeatureContext | "
            f"Job: {job_name} | Env: {env} | Date: {process_date}"
        )

        # Load full merged configuration
        self.config = FeatureConfigLoader.get_full_config(
            job_name=self.job_name,
            env=self.env
        )

        Logger.info("FeatureContext configuration loaded successfully.")

    # --------------------------------------------------
    # Config Access
    # --------------------------------------------------
    def get_config(self, key_path: str = None, default=None):
        """
        Retrieve configuration value using dot notation.

        Example:
            get_config("job.input_path")
        """

        if key_path is None:
            return self.config

        keys = key_path.split(".")
        value = self.config

        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default

    # --------------------------------------------------
    # Spark Handling
    # --------------------------------------------------
    def set_spark(self, spark_session):
        """
        Attach SparkSession to context.
        """
        self.spark = spark_session
        Logger.info("Spark session attached to FeatureContext.")

    def get_spark(self):
        """
        Retrieve SparkSession.
        """
        if self.spark is None:
            raise RuntimeError("Spark session has not been initialized.")
        return self.spark

    # --------------------------------------------------
    # Runtime Metadata
    # --------------------------------------------------
    def get_process_date(self):
        return self.process_date

    def get_job_name(self):
        return self.job_name

    def get_environment(self):
        return self.env

    def get_start_time(self):
        return self.start_time