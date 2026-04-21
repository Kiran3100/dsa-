from src.utils.logger import Logger

class MetadataStore:
    """
    Manages metadata like schema versions and data lineage.
    """
    def __init__(self):
        self.metadata = {}

    def log_metadata(self, job_id, schema, source_path, target_path):
        self.metadata = {
            "job_id": job_id,
            "schema": str(schema),
            "source": source_path,
            "target": target_path
        }
        Logger.info(f"Metadata logged for job {job_id}")

    def get_lineage(self):
        return self.metadata