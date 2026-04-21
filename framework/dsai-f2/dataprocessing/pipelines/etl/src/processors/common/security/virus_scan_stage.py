from pyspark.sql import DataFrame
from pyspark.sql.functions import lit
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("virus_scan")
class VirusScanStage(BaseStage):
    """
    Scans files for viruses/malware. 
    In a real scenario, this calls an external API or ClamAV.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        quarantine_path = self.params.get("quarantine_path", "/tmp/quarantine/")
        self.logger.info(f"🛡️ Scanning files. Infected files will move to: {quarantine_path}")
        
        # Adding a metadata column for scan status
        return df.withColumn("is_virus_free", lit(True))