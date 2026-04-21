"""
Metadata Manager — Task 5 (Validation)

Logs pipeline execution metadata to a Delta table for lineage tracking.
Records: job_id, stage_name, row_count, column_count, schema, timestamp.

YAML config example:
    - name: "metadata_manager"
      type: "metadata_manager"
      params:
        metadata_path: "D:/DSAI_Fusion_Dummy_Gold/metadata/feature_lineage"
"""

import json
import datetime
from pyspark.sql import DataFrame
from pyspark.sql.types import (
    StructType, StructField,
    StringType, LongType, TimestampType
)

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("metadata_manager")
class MetadataManager(FeatureBaseStage):
    """
    Captures schema + stats at each pipeline stage and writes to Delta.
    Does NOT transform data — returns df unchanged.
    """

    METADATA_SCHEMA = StructType([
        StructField("job_id",        StringType(),    False),
        StructField("stage_name",    StringType(),    False),
        StructField("row_count",     LongType(),      False),
        StructField("column_count",  LongType(),      False),
        StructField("columns_list",  StringType(),    False),
        StructField("schema_json",   StringType(),    False),
        StructField("log_timestamp", TimestampType(), False),
    ])

    def process(self, df: DataFrame) -> DataFrame:

        metadata_path = self.get_param(
            "metadata_path",
            "D:/DSAI_Fusion_Dummy_Gold/metadata/feature_lineage"
        )
        stage_name = self.get_param("stage_name", "unknown_stage")
        job_id     = self.context.get_config().get("job_id", "unknown_job")

        self.log_info(f"Logging metadata for stage: [{stage_name}]")

        try:
            row_count    = df.count()
            column_count = len(df.columns)
            columns_list = json.dumps(df.columns)
            schema_json  = json.dumps(df.schema.jsonValue())
            log_ts       = datetime.datetime.utcnow()

            metadata_row = [(
                job_id,
                stage_name,
                row_count,
                column_count,
                columns_list,
                schema_json,
                log_ts
            )]

            metadata_df = self.spark.createDataFrame(
                metadata_row,
                self.METADATA_SCHEMA
            )

            metadata_df.write \
                .format("delta") \
                .mode("append") \
                .save(metadata_path)

            self.log_info(
                f"✅ Metadata logged | "
                f"job: {job_id} | stage: {stage_name} | "
                f"rows: {row_count} | cols: {column_count}"
            )

        except Exception as e:
            # Non-fatal — metadata logging should never stop the pipeline
            self.log_warning(f"Metadata logging failed (non-fatal): {str(e)}")

        return df