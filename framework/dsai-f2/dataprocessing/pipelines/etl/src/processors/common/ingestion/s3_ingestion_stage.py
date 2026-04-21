"""
Reads files (Parquet, CSV, JSON) from S3 or Object Storage.
"""
from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("s3_ingestion")
class S3IngestionStage(BaseStage):
    """
    Reads data from S3 storage.
    Params:
        path (str): S3 URI (e.g., s3a://bucket/data/)
        format (str): file format like 'parquet', 'csv', 'json'.
        options (dict): Additional Spark read options (e.g., header: True).
    """
    def execute(self, df: DataFrame = None) -> DataFrame:
        path = self.params.get("path")
        file_format = self.params.get("format", "parquet")
        options = self.params.get("options", {})
        
        self.logger.info(f"☁️ S3 Ingestion: Reading {file_format} from {path}")
        
        return self.context.spark.read.format(file_format) \
            .options(**options).load(path)