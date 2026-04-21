# src/processors/common/silver/transform/cast_types_stage.py
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    IntegerType, LongType, DoubleType, FloatType,
    StringType, BooleanType, DateType, TimestampType
)

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


# Supported type aliases → Spark types
_TYPE_MAP = {
    "integer":   IntegerType(),
    "int":       IntegerType(),
    "long":      LongType(),
    "bigint":    LongType(),
    "double":    DoubleType(),
    "float":     FloatType(),
    "string":    StringType(),
    "str":       StringType(),
    "boolean":   BooleanType(),
    "bool":      BooleanType(),
    "date":      DateType(),
    "timestamp": TimestampType(),
}


@StageRegistry.register("cast_types")
class CastTypesStage(BaseStage):
    """
    Casts columns to target Spark types declared in config.
    Invalid values become null after casting (Spark default).
    Pair with null_handler_stage to drop/fill those nulls.

    Replaces your POC's implicit pandas type handling.

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      cast_types:
        list_price: double
        quantity:   integer
        stock:      integer
        order_date: date
    """

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== CAST TYPES STAGE STARTED ==========")

        if df is None:
            self.logger.error("Received None DataFrame. Skipping stage.")
            return None

        self.logger.info(f"Incoming schema: {df.schema.simpleString()}")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("cast_types", self.params)
        )

        if not params:
            self.logger.warning(
                "No type mappings configured in cast_types. "
                "Stage is a no-op."
            )
            return df

        self.logger.info(f"Type cast mappings: {params}")

        result_df = df
        existing  = set(df.columns)

        for col_name, type_str in params.items():
            # ── Validate column exists ─────────────────────────────
            if col_name not in existing:
                self.logger.warning(
                    f"  Column '{col_name}' not found — skipping cast. "
                    f"Available: {list(existing)}"
                )
                continue

            # ── Resolve type string → Spark type ──────────────────
            type_key = type_str.lower().strip()
            if type_key not in _TYPE_MAP:
                raise ValueError(
                    f"CastTypesStage: unsupported type '{type_str}' for column "
                    f"'{col_name}'. Supported: {list(_TYPE_MAP.keys())}"
                )

            spark_type = _TYPE_MAP[type_key]
            result_df  = result_df.withColumn(
                col_name, F.col(col_name).cast(spark_type)
            )

            self.logger.info(f"  Cast: '{col_name}' → {type_str}")

        self.logger.info(f"Output schema: {result_df.schema.simpleString()}")
        self.logger.info("========== CAST TYPES STAGE COMPLETED ==========")

        return result_df