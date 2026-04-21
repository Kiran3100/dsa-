"""
Azure Blob Storage adapter.
"""
from app.storage.adapters.base import StorageAdapter
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AzureBlobStorageAdapter(StorageAdapter):

    def __init__(self, endpoint_url: str, container_name: str):
        from azure.storage.blob import BlobServiceClient
        self.container = container_name
        self.client    = BlobServiceClient(account_url=endpoint_url)
        logger.info(f"AzureBlobStorageAdapter initialized: container={container_name}")

    def upload(self, file, destination_path: str) -> str:
        blob_client = self.client.get_blob_client(
            container=self.container,
            blob=destination_path,
        )
        file.file.seek(0)
        blob_client.upload_blob(file.file, overwrite=True)
        url = f"azure://{self.container}/{destination_path}"
        logger.info(f"File uploaded to Azure: {url}")
        return url
