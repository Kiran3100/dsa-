from pyspark.sql import DataFrame
from pyspark.sql.functions import col, sha2, lit
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("pii_masking")
class PiiMaskingStage(BaseStage):
    """
    Masks sensitive columns to protect user privacy.
    
    Configuration (YAML):
        columns (list): List of columns to mask.
        method (str): "hash" (default) or "redact".
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        columns = self.params.get("columns", [])
        method = self.params.get("method", "hash")
        
        self.logger.info(f"🛡️ Masking PII data in columns: {columns} using {method}")
        
        for c in columns:
            if c in df.columns:
                if method == "hash":
                    # SHA-256 is standard for one-way hashing
                    df = df.withColumn(c, sha2(col(c).cast("string"), 256))
                else:
                    # Redacting with a fixed string
                    df = df.withColumn(c, lit("REDACTED"))
        return df