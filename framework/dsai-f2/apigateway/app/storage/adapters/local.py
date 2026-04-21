"""
Replaces: app/storage/adapters/local.py
"""
import os
from app.storage.adapters.base import StorageAdapter
from app.utils.logger import get_logger

logger = get_logger(__name__)


class LocalStorageAdapter(StorageAdapter):

    def __init__(self, base_path: str):
        self.base_path = base_path
        logger.info(f"LocalStorageAdapter initialized: base_path={base_path}")

    def upload(self, upload_file, target_path: str) -> str:
        os.makedirs(os.path.dirname(target_path), exist_ok=True)

        with open(target_path, "wb") as f:
            upload_file.file.seek(0)
            f.write(upload_file.file.read())

        logger.info(f"File saved locally: {target_path}")
        return target_path
