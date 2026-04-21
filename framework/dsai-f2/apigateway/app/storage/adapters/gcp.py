"""
Google Cloud Storage adapter.
"""
from app.storage.adapters.base import StorageAdapter
from app.utils.logger import get_logger

logger = get_logger(__name__)


class GCSStorageAdapter(StorageAdapter):

    def __init__(self, bucket_name: str, project_id: str):
        from google.cloud import storage
        self.bucket_name = bucket_name
        self.client      = storage.Client(project=project_id)
        self.bucket      = self.client.bucket(bucket_name)
        logger.info(f"GCSStorageAdapter initialized: bucket={bucket_name}, project={project_id}")

    def upload(self, file, destination_path: str) -> str:
        blob = self.bucket.blob(destination_path)
        file.file.seek(0)
        blob.upload_from_file(file.file)
        url = f"gs://{self.bucket_name}/{destination_path}"
        logger.info(f"File uploaded to GCS: {url}")
        return url
