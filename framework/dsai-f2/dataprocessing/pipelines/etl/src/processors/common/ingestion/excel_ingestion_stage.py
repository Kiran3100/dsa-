# processors/common/ingestion/excel_ingestion_stage.py
from pyspark.sql import DataFrame
from pyspark.sql.types import StructType
import pandas as pd
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("excel_ingestion")
class ExcelIngestionStage(BaseStage):
    """
    Reads Excel file → Spark DataFrame.
    Uses pandas for reading (Spark has no native Excel reader).
    Converts to Spark DataFrame for distributed processing.
    """
    def execute(self, df: DataFrame = None) -> DataFrame:
        source_config = self.context.config.get("source", {})

        file_path   = source_config.get("path")
        sheet_name  = source_config.get("sheet_name", 0)      # 0 = first sheet
        skip_rows   = source_config.get("skip_rows", 0)
        header_row  = source_config.get("header_row", 0)
        conn_name   = source_config.get("connection")

        # ── Resolve full path via connection ───────────────────────
        if conn_name:
            conn = self.context.get_connection(conn_name)
            if hasattr(conn, "resolve_path"):
                file_path = conn.resolve_path(file_path)

        self.logger.info(f"📊 Reading Excel: {file_path} | sheet={sheet_name}")

        # ── Read via pandas (supports local, UNC, S3 with s3fs) ───
        pdf = pd.read_excel(
            file_path,
            sheet_name = sheet_name,
            skiprows   = skip_rows,
            header     = header_row,
            dtype      = str,          # ← read everything as string first
                                       #    let Silver fix types
            engine     = "openpyxl"
        )

        # ── Clean column names ─────────────────────────────────────
        pdf.columns = (
            pdf.columns
               .str.strip()
               .str.lower()
               .str.replace(r"[^a-z0-9]+", "_", regex=True)
               .str.strip("_")
        )

        self.logger.info(
            f"📥 Loaded {len(pdf)} rows, {len(pdf.columns)} cols: {list(pdf.columns)}"
        )

        # ── Safe PySpark Serialization ─────────────────────────────
        # Mixed types (strings and NaN floats) cause recursive type checking in PySpark 3.5+
        pdf = pdf.fillna("")
        
        # ── Safe JVM Handoff (Bypass PySpark Pickle Bugs) ──────────
        # Windows cloudpickle often hits infinite recursion when serializing Pandas types 
        # or capturing PySpark Stage execution context scopes. Writing to a temporary 
        # file and letting Spark's JVM read it directly entirely avoids serialization bugs.
        import tempfile
        import os
        import uuid
        
        tmp_dir = tempfile.gettempdir()
        tmp_file = os.path.join(tmp_dir, f"excel_ingest_{uuid.uuid4().hex}.csv")
        
        try:
            # Save Pandas DF to a temporary CSV
            pdf.to_csv(tmp_file, index=False, header=True, escapechar='\\')
            
            # Read directly via Spark JVM
            spark = self.context.spark
            spark_df = spark.read.option("header", "true").csv(tmp_file)
            
            # Force evaluation so we can safely delete the temp file immediately
            spark_df.cache().count()
            
            return spark_df
        finally:
            # Clean up the temp file
            if os.path.exists(tmp_file):
                try:
                    os.remove(tmp_file)
                except Exception as e:
                    self.logger.warning(f"Could not delete temp file {tmp_file}: {e}")