"""
Reads streaming or batch data from Kafka topics.
"""
from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("kafka_ingestion")
class KafkaIngestionStage(BaseStage):
    """
    Ingests events from Kafka.
    Params:
        kafka_options (dict): Kafka connection and subscription params.
    """
    def execute(self, df: DataFrame = None) -> DataFrame:
        kafka_opts = self.params.get("kafka_options", {})
        
        self.logger.info(f"🗄️ Kafka Ingestion: Subscribed to {kafka_opts.get('subscribe')}")
        
        return self.context.spark.read.format("kafka") \
            .options(**kafka_opts).load()