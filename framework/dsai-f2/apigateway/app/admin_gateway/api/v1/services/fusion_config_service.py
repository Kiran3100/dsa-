from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.fusion_config import FusionConfigCreate, FusionConfigUpdate
from app.database.operations.fusion_config import (
    create_fusion_config,
    get_fusion_config,
    get_all_fusion_configs_by_customer_id,
    update_fusion_config,
    delete_fusion_config,
)


def create_fusion_config_service(db: Session, data: FusionConfigCreate, current_user: User):
    """Creates a new fusion configuration for the current user."""
    return create_fusion_config(db, data, current_user)


def get_fusion_config_service(db: Session, fusion_config_id: int):
    """Fetches a single fusion config by ID."""
    return get_fusion_config(db, fusion_config_id)


def get_all_fusion_configs_service(db: Session, customer_id: int, current_user: User):
    """Fetches all fusion configurations."""
    return get_all_fusion_configs_by_customer_id(db, customer_id, current_user)


def update_fusion_config_service(db: Session, fusion_config_id: int, data: FusionConfigUpdate):
    """Updates an existing fusion configuration."""
    return update_fusion_config(db, fusion_config_id, data)


def delete_fusion_config_service(db: Session, fusion_config_id: int):
    """Deletes a fusion configuration by ID."""
    return delete_fusion_config(db, fusion_config_id)
