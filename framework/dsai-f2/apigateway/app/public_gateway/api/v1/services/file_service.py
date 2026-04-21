"""
File service.
Handles file uploads, storage, and metadata management.
"""
import os
import uuid
import hashlib

from sqlalchemy.orm import Session
from app.storage.factory import get_storage_adapter
#from app.database.factory import get_operations
from app.database.operations.storage_provider import get_storage_provider_config
from app.database.operations.file_storage import insert_file_storage
from app.config.config import ENVIRONMENT
from app.utils.logger import get_logger

logger = get_logger(__name__)


def calculate_checksum(file_obj, algo: str = "sha256") -> str:
    hash_func = hashlib.sha256() if algo == "sha256" else hashlib.md5()
    file_obj.seek(0)
    for chunk in iter(lambda: file_obj.read(8192), b""):
        hash_func.update(chunk)
    file_obj.seek(0)
    return hash_func.hexdigest()


def get_file_size(file_obj) -> int:
    file_obj.seek(0, 2)
    size = file_obj.tell()
    file_obj.seek(0)
    return size


def store_file(
    db:          Session,
    customer_id: int,
    user_id:     int,
    upload_file,
    access_level: str,
) -> dict:
    #ops = get_operations()

    # ── 1. Get storage config ──
    #storage_cfg = ops.get_storage_provider_config(db, customer_id, ENVIRONMENT)
    storage_cfg = get_storage_provider_config(db, customer_id, ENVIRONMENT)
    if not storage_cfg:
        raise RuntimeError("Storage provider configuration not found")

    provider  = storage_cfg.provider.upper()
    base_path = (storage_cfg.base_path or "").strip()

    # ── 2. Generate file identity ──
    file_id       = str(uuid.uuid4())
    original_name = upload_file.filename
    storage_key   = f"{file_id}_{original_name}"
    if base_path:
        storage_key = f"{base_path.rstrip('/')}/{storage_key}"

    file_obj = upload_file.file

    # ── 3. Compute metadata ──
    size      = get_file_size(file_obj)
    checksum  = calculate_checksum(file_obj)
    file_type = os.path.splitext(original_name)[1].lstrip(".").lower()

    logger.info(f"Storing file: name={original_name}, size={size}, provider={provider}")

    # ── 4. Upload to storage provider ──
    cfg_dict = {
        "provider":       storage_cfg.provider,
        "bucket_name":    storage_cfg.bucket_name,
        "container_name": storage_cfg.container_name,
        "base_path":      storage_cfg.base_path,
        "region":         storage_cfg.region,
        "project_id":     storage_cfg.project_id,
        "endpoint_url":   storage_cfg.endpoint_url,
    }
    adapter   = get_storage_adapter(cfg_dict)
    file_path = adapter.upload(upload_file, storage_key)

    # ── 5. Insert metadata to DB ──
    file = insert_file_storage(
        db,
        file_id          = file_id,
        customer_id      = customer_id,
        user_id          = user_id,
        file_name        = original_name,
        file_path        = file_path,
        size             = size,
        file_type        = file_type,
        access_level     = access_level,
        storage_provider = provider,
        checksum         = checksum,
    )

    logger.info(f"File stored: file_id={file_id}, path={file_path}")

    return {
        "file_id":          file.file_id,
        "file_name":        file.file_name,
        "file_path":        file.file_path,
        "file_size_bytes":  file.file_size_bytes,
        "file_type":        file.file_type,
        "access_level":     file.access_level,
        "storage_provider": file.storage_provider,
        "checksum":         file.checksum,
    }
