# =============================================================
# src/processors/common/transform/audit_columns_stage.py
# -------------------------------------------------------------
# Adds audit / lineage metadata columns to every DataFrame
# that passes through the Bronze (and Silver) pipeline.
#
# Supported column value expressions
# ------------------------------------
# current_timestamp  → pyspark F.current_timestamp()
# current_date       → pyspark F.current_date()
# <any other str>    → treated as a string literal  F.lit(value)
#
# Config (from stage_params.audit_columns.columns in job YAML)
# -------------------------------------------------------------
# stage_params:
#   audit_columns:
#     columns:
#       ingestion_timestamp: current_timestamp
#       ingestion_date:      current_date
#       pipeline_name:       bronze_ingestion_pipeline
#       source_system:       price_csv
#       source_file:         "price.csv"
# =============================================================

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


# Map of reserved expression keywords → Spark column factories
_EXPR_MAP = {
    "current_timestamp": F.current_timestamp,
    "current_date":      F.current_date,
}


@StageRegistry.register("audit_columns")
class AuditColumnsStage(BaseStage):
    """
    Appends audit metadata columns to the incoming DataFrame.

    Column expressions are resolved in this order:
      1. Reserved keyword  →  Spark function  (e.g. current_timestamp)
      2. Anything else     →  string literal  (e.g. "price_csv")

    Job-level stage_params.audit_columns.columns override the
    pipeline-level defaults, so each job carries its own
    source_system / source_file values without touching the
    shared pipeline YAML.
    """

    def execute(self, df: DataFrame) -> DataFrame:
        # ── Merge pipeline-level defaults with job-level overrides ─
        pipeline_params = (
            self.context.config
                .get("stage_params", {})
                .get("audit_columns", {})
                .get("columns", {})
        )

        # Job-level overrides are already merged into full_config by
        # ConfigLoader, so pipeline_params already reflects the merge.
        columns: dict = pipeline_params

        if not columns:
            self.logger.warning(
                "audit_columns: no columns configured — "
                "stage is a no-op for this run."
            )
            return df

        self.logger.info(
            f"📝 Adding {len(columns)} audit column(s): {list(columns.keys())}"
        )

        result_df = df
        for col_name, expression in columns.items():
            if expression in _EXPR_MAP:
                # e.g. current_timestamp → F.current_timestamp()
                col_value = _EXPR_MAP[expression]()
            else:
                # e.g. "price_csv" → F.lit("price_csv")
                col_value = F.lit(str(expression))

            result_df = result_df.withColumn(col_name, col_value)
            self.logger.debug(f"  ✔ Added column: {col_name} = {expression}")

        return result_df