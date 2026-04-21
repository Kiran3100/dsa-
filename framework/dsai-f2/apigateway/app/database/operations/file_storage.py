"""
File storage DB operations — SQLAlchemy ORM.
"""
from sqlalchemy.orm import Session
from app.models.file_storage import FileStorage
from app.utils.logger import get_logger

logger = get_logger(__name__)


def insert_file_storage(db: Session, **data) -> FileStorage:
    """Inserts file metadata record into file_storage table."""
    file = FileStorage(
        file_id          = data["file_id"],
        customer_id      = data["customer_id"],
        uploaded_by      = data["user_id"],
        file_name        = data["file_name"],
        file_path        = data["file_path"],
        file_size_bytes  = data["size"],
        file_type        = data["file_type"],
        access_level     = data["access_level"],
        storage_provider = data["storage_provider"],
        checksum         = data["checksum"],
        status           = "ACTIVE",
        virus_scan_status = "PENDING",
    )
    db.add(file)
    db.flush()
    db.refresh(file)
    logger.info(f"File inserted: file_id={file.file_id}, customer_id={file.customer_id}")
    return file


def get_file_by_id(db: Session, file_id: str) -> FileStorage | None:
    return db.query(FileStorage).filter(FileStorage.file_id == file_id).first()


def get_files_by_customer(db: Session, customer_id: int) -> list[FileStorage]:
    return (
        db.query(FileStorage)
        .filter(
            FileStorage.customer_id == customer_id,
            FileStorage.status      == "ACTIVE",
        )
        .all()
    )
