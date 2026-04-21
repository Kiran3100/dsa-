# Path updated to follow the new standard
from ....common.security.pii_masking_stage import PiiMaskingStage
from .....pipeline.stage_registry import StageRegistry
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, regexp_replace

@StageRegistry.register("ecommerce_pii_processor")
class EcommercePiiProcessor(PiiMaskingStage):
    def execute(self, df: DataFrame) -> DataFrame:
        # Step 1: Run standard masking first
        df = super().execute(df)
        
        # Step 2: Custom domain-based masking for Ecommerce
        if "email" in df.columns:
            self.logger.info("📧 Custom Masking: Keeping email domain for Ecommerce")
            df = df.withColumn("email", regexp_replace(col("email"), r".*@", "*****@"))
        return df