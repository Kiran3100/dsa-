"""
Data Type Router — Task 1

Classifies all DataFrame columns into three buckets:
    - numerical   : IntegerType, DoubleType, FloatType, LongType
    - categorical : StringType, BooleanType
    - text_ts     : TimestampType, DateType, hinted text columns

Result stored in context.column_routing so ALL downstream
processors know which columns to process without re-scanning.
"""

from pyspark.sql import DataFrame
from pyspark.sql.types import (
    IntegerType, LongType, DoubleType, FloatType, DecimalType,
    StringType, BooleanType,
    TimestampType, DateType
)

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("data_type_router")
class DataTypeRouter(FeatureBaseStage):
    """
    Scans DataFrame schema → classifies each column →
    stores result in context.column_routing.

    Downstream processors simply read:
        routing = self.context.column_routing
        cols = routing["numerical"]
    """

    NUMERICAL_TYPES   = (IntegerType, LongType, DoubleType, FloatType, DecimalType)
    CATEGORICAL_TYPES = (StringType, BooleanType)
    TIMESERIES_TYPES  = (TimestampType, DateType)

    def process(self, df: DataFrame) -> DataFrame:

        self.log_info("Starting column classification...")

        # Columns user explicitly wants treated as text (from YAML params)
        text_hints = self.get_param("text_col_hint", [])

        numerical   = []
        categorical = []
        text_ts     = []

        for field in df.schema.fields:

            col_name = field.name
            col_type = field.dataType

            # Rule 1: Timestamp/Date → always text_ts pipeline
            if isinstance(col_type, self.TIMESERIES_TYPES):
                text_ts.append(col_name)

            # Rule 2: Numeric types → numerical pipeline
            elif isinstance(col_type, self.NUMERICAL_TYPES):
                numerical.append(col_name)

            # Rule 3: String — check if user hinted it as free text
            elif isinstance(col_type, StringType):
                if col_name in text_hints:
                    text_ts.append(col_name)
                else:
                    categorical.append(col_name)

            # Rule 4: Boolean → categorical pipeline
            elif isinstance(col_type, BooleanType):
                categorical.append(col_name)

            # Rule 5: Unknown → categorical (safe default)
            else:
                self.log_warning(
                    f"Unknown type '{col_type}' for '{col_name}'"
                    f" → defaulting to categorical"
                )
                categorical.append(col_name)

        # Store routing in context for ALL downstream processors
        self.context.column_routing = {
            "numerical":   numerical,
            "categorical": categorical,
            "text_ts":     text_ts
        }

        self.log_info(f"Numerical   ({len(numerical)}):   {numerical}")
        self.log_info(f"Categorical ({len(categorical)}): {categorical}")
        self.log_info(f"Text/TS     ({len(text_ts)}):     {text_ts}")

        # Does NOT transform data — just classifies and returns as-is
        return df