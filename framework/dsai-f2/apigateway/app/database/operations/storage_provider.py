"""
Storage provider config DB operations — SQLAlchemy ORM.
"""
from sqlalchemy.orm import Session
from app.models.storage_provider_config import StorageProviderConfig
from app.utils.logger import get_logger

logger = get_logger(__name__)


def get_storage_provider_config(
    db: Session, customer_id: int, environment: str
) -> StorageProviderConfig | None:
    """Retrieves storage config for a customer + environment."""
    logger.info(f"Fetching storage config: customer_id={customer_id}, environment={environment}")
    return (
        db.query(StorageProviderConfig)
        .filter(
            StorageProviderConfig.customer_id  == customer_id,
            StorageProviderConfig.environment  == environment,
        )
        .first()
    )


def get_all_storage_configs(db: Session, customer_id: int) -> list[StorageProviderConfig]:
    return (
        db.query(StorageProviderConfig)
        .filter(StorageProviderConfig.customer_id == customer_id)
        .all()
    )
