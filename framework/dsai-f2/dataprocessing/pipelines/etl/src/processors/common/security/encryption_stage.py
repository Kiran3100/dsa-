from pyspark.sql import DataFrame
from pyspark.sql.functions import expr
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("encryption")
class EncryptionStage(BaseStage):
    """
    Encrypts specific columns using Spark's built-in AES encryption.
    Requires an encryption key to be provided via configuration or secret manager.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        columns = self.params.get("columns", [])
        key = self.params.get("encryption_key") # Should ideally come from a Secret Manager
        
        if not key:
            self.logger.error("❌ Encryption key is missing!")
            raise ValueError("Encryption key required for EncryptionStage")

        self.logger.info(f"🔐 Encrypting columns: {columns}")
        
        for c in columns:
            if c in df.columns:
                # Using Spark SQL's aes_encrypt (standard in modern Spark)
                df = df.withColumn(c, expr(f"base64(aes_encrypt({c}, '{key}'))"))
        return df