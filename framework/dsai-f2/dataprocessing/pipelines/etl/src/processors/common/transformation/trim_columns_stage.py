"""
Trims whitespace from all string columns.
"""

from pyspark.sql import DataFrame
from pyspark.sql.functions import trim, col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("trim_columns_stage")
class TrimColumnsStage(BaseStage):

    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None

        self.logger.info("✂️ Trimming whitespace from string columns.")

        for column_name, dtype in df.dtypes:
            if dtype == "string":
                df = df.withColumn(column_name, trim(col(column_name)))

        return df