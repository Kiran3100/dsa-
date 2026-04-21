"""
Interaction Processor — Task 2

Creates new features by combining two numerical columns.
Supports: multiply, add, subtract, divide, ratio operations.

YAML config example:
    - name: "price_demand_interaction"
      type: "interaction_processor"
      params:
        column_a: "list_price"
        column_b: "demand_qty"
        operation: "multiply"
        output_column: "price_x_demand"
"""

from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("interaction_processor")
class InteractionProcessor(FeatureBaseStage):
    """
    Creates interaction features by combining two numerical columns.
    Output column name is configurable via YAML params.
    """

    def process(self, df: DataFrame) -> DataFrame:

        col_a      = self.get_param("column_a")
        col_b      = self.get_param("column_b")
        operation  = self.get_param("operation", "multiply")
        output_col = self.get_param(
            "output_column", f"{col_a}_{operation}_{col_b}"
        )

        if not col_a or not col_b:
            self.log_warning("InteractionProcessor: 'column_a' or 'column_b' missing — skipping.")
            return df

        if col_a not in df.columns:
            self.log_warning(f"InteractionProcessor: column '{col_a}' not found — skipping.")
            return df

        if col_b not in df.columns:
            self.log_warning(f"InteractionProcessor: column '{col_b}' not found — skipping.")
            return df

        self.log_info(
            f"Creating interaction: {col_a} [{operation}] {col_b} → '{output_col}'"
        )

        try:
            if operation == "multiply":
                df = df.withColumn(output_col, F.col(col_a) * F.col(col_b))

            elif operation == "add":
                df = df.withColumn(output_col, F.col(col_a) + F.col(col_b))

            elif operation == "subtract":
                df = df.withColumn(output_col, F.col(col_a) - F.col(col_b))

            elif operation == "divide":
                # Epsilon avoids division by zero
                df = df.withColumn(
                    output_col,
                    F.col(col_a) / (F.col(col_b) + F.lit(0.0001))
                )

            elif operation == "ratio":
                # Safe ratio: col_a / (col_a + col_b)
                df = df.withColumn(
                    output_col,
                    F.col(col_a) / (F.col(col_a) + F.col(col_b) + F.lit(0.0001))
                )

            else:
                self.log_warning(
                    f"Unknown operation '{operation}' — skipping."
                )
                return df

            self.log_info(f"✅ Interaction feature '{output_col}' created.")
            return df

        except Exception as e:
            self.log_error(f"Interaction failed: {str(e)}")
            raise