from pyspark.sql import SparkSession
from src.utils.logger import Logger

class SparkBuilder:
    @staticmethod
    def get_session(config):
        app_name = config.get("job_name", "DSAI_Training_Job")
        spark_settings = config.get("spark_config", {})
        
        Logger.info(f"Initializing Spark Session for {app_name} with custom overrides...")
        
        builder = SparkSession.builder.appName(app_name)
        
        # Apply all Spark overrides from YAML (Dev/Prod settings)
        for key, value in spark_settings.items():
            builder = builder.config(key, value)
            Logger.debug(f"Spark Config Applied: {key} = {value}")
            
        return builder.getOrCreate()