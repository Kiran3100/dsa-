from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.idp_config import IdpConfigCreate, IdpConfigUpdate
from app.database.operations.idp_config import (
    create_idp_config,
    get_idp_config,
    get_all_idp_configs,
    get_idp_configs_by_fusion_id,
    update_idp_config,
    delete_idp_config,
)


def create_idp_config_service(db: Session, data: IdpConfigCreate, current_user: User):
    """Creates a new Identity Provider configuration for the current user."""
    return create_idp_config(db, data, current_user)


def get_idp_config_service(db: Session, idp_id: int):
    """Fetches a single IDP config by ID."""
    return get_idp_config(db, idp_id)


def get_all_idp_configs_service(db: Session):
    """Fetches all IDP configurations."""
    return get_all_idp_configs(db)


def get_idp_configs_by_fusion_id_service(db: Session, fusion_config_id: int, current_user: User):
    """Fetches all IDP configs for a given fusion config ID."""
    return get_idp_configs_by_fusion_id(db, fusion_config_id, current_user)


def update_idp_config_service(db: Session, idp_id: int, data: IdpConfigUpdate):
    """Updates an existing IDP configuration."""
    return update_idp_config(db, idp_id, data)


def delete_idp_config_service(db: Session, idp_id: int):
    """Deletes an IDP configuration by ID."""
    return delete_idp_config(db, idp_id)