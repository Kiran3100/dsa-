"""
Removes duplicate rows from a DataFrame based on specified columns.
"""

from pyspark.sql import DataFrame
from pyspark.sql.functions import col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("duplicate_removal_stage")
class DuplicateRemovalStage(BaseStage):

    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None

        self.logger.info("Removing duplicate rows based on specified columns.")

        # Example: {"key_cols": ["col1", "col2"]}
        key_cols = self.params.get("key_cols", [])

        if not key_cols:
            self.logger.error("❌ 'key_cols' is mandatory for DuplicateRemovalStage.")
            return df

        # Remove duplicates
        return df.dropDuplicates(*key_cols)