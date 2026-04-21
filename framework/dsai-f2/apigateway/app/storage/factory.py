"""
Storage factory returns the correct adapter based on provider value from DB.
DB enum values: LOCAL, S3, AZURE, GCP
Storage factory accepts both S3 and AWS to handle either convention.
"""
from app.storage.adapters.base import StorageAdapter
from app.utils.logger import get_logger

logger = get_logger(__name__)


def get_storage_adapter(cfg: dict) -> StorageAdapter:
    provider = cfg["provider"].upper()
    logger.info(f"Getting storage adapter for provider: {provider}")

    if provider in ("LOCAL", "INTERNAL"):
        from app.storage.adapters.local import LocalStorageAdapter
        return LocalStorageAdapter(cfg["base_path"])

    elif provider in ("S3", "AWS"):        # S3 = DB enum value, AWS = legacy alias
        from app.storage.adapters.aws import S3StorageAdapter
        return S3StorageAdapter(
            bucket_name=cfg["bucket_name"],
            region=cfg["region"],
        )

    elif provider == "AZURE":
        from app.storage.adapters.azure import AzureBlobStorageAdapter
        return AzureBlobStorageAdapter(
            endpoint_url=cfg["endpoint_url"],
            container_name=cfg["container_name"],
        )

    elif provider == "GCP":
        from app.storage.adapters.gcp import GCSStorageAdapter
        return GCSStorageAdapter(
            bucket_name=cfg["bucket_name"],
            project_id=cfg["project_id"],
        )

    else:
        raise ValueError(f"Unsupported storage provider: {provider}")
