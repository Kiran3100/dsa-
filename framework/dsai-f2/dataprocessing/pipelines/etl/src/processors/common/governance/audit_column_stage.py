from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("audit_columns")
class AuditColumnStage(BaseStage):
    """
    Adds technical metadata columns to the DataFrame for auditing purposes.

    Reads the `columns` dict from stage params:
        columns:
            ingestion_timestamp: current_timestamp   # → current_timestamp()
            ingestion_date:      current_date         # → current_date()
            pipeline_name:       my_pipeline          # → lit("my_pipeline")
            source_system:       orders_db            # → lit("orders_db")

    Always ensures `load_timestamp` and `job_id` are present as a safety net.
    """

    # Map of known function keywords → PySpark functions
    _FUNC_MAP = {
        "current_timestamp": F.current_timestamp,
        "current_date":      F.current_date,
    }

    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None

        job_id      = self.params.get("job_id", self.context.job_context.job_id
                                      if self.context and hasattr(self.context, "job_context")
                                      else "manual_run")
        columns_cfg = self.params.get("columns", {})

        self.logger.info(
            f"AuditColumnStage: adding {list(columns_cfg.keys()) or ['load_timestamp', 'job_id']}"
        )

        # ── Apply configured columns ───────────────────────────────
        for col_name, col_value in columns_cfg.items():
            func = self._FUNC_MAP.get(str(col_value).strip())
            if func is not None:
                df = df.withColumn(col_name, func())
            else:
                # Treat as a literal string (pipeline_name, source_system, etc.)
                df = df.withColumn(col_name, F.lit(str(col_value)))

        # ── Always ensure base audit columns exist ─────────────────
        if "load_timestamp" not in columns_cfg:
            df = df.withColumn("load_timestamp", F.current_timestamp())
        if "job_id" not in columns_cfg:
            df = df.withColumn("job_id", F.lit(job_id))

        return df