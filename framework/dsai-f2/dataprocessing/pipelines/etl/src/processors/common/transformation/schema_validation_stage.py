"""
Validates DataFrame schema against expected schema.
"""

from pyspark.sql import DataFrame
from pyspark.sql.types import StructType
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("schema_validation_stage")
class SchemaValidationStage(BaseStage):

    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None

        self.logger.info("Validating DataFrame schema against expected schema.")

        expected_schema = self.params.get("expected_schema")
        if not expected_schema:
            self.logger.error("❌ 'expected_schema' is mandatory for SchemaValidationStage.")
            return df

        # Validate schema
        if not isinstance(expected_schema, StructType):
            self.logger.error("❌ 'expected_schema' must be a StructType.")
            return df

        # Check if all expected columns exist in DataFrame
        missing_cols = [col_name for col_name in expected_schema.fieldNames() if col_name not in df.columns]
        if missing_cols:
            self.logger.error(f"❌ Missing columns in DataFrame: {missing_cols}")
            return df

        # Check if all DataFrame columns are in expected schema
        extra_cols = [col_name for col_name in df.columns if col_name not in expected_schema.fieldNames()]
        if extra_cols:
            self.logger.warning(f"⚠️ Extra columns in DataFrame: {extra_cols}")

        return df
