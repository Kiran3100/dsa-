from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.storage_provider import StorageProviderCreate, StorageProviderUpdate
from app.database.operations.storage_provider_config import (
    create_storage_provider,
    get_storage_provider,
    get_all_storage_providers,
    update_storage_provider,
    delete_storage_provider,
)

#here we are creating storage_provider service call for create
def create_storage_provider_service(db: Session, data: StorageProviderCreate, current_user: User):
    """Creates a new storage provider scoped to the current user's role."""
    return create_storage_provider(db, data, current_user)


#here we are creating storage_provider service call for get
def get_storage_provider_service(db: Session, storage_provider_id: int):
    """Fetches a single storage provider by ID."""
    return get_storage_provider(db, storage_provider_id)


#here we are creating storage_provider service call for get_all
def get_all_storage_providers_service(db: Session):
    """Fetches all storage providers."""
    return get_all_storage_providers(db)


#here we are creating storage_provider service call for update
def update_storage_provider_service(db: Session, storage_provider_id: int, data: StorageProviderUpdate):
    """Updates an existing storage provider."""
    return update_storage_provider(db, storage_provider_id, data)

#here we are creating storage_provider service call for delete
def delete_storage_provider_service(db: Session, storage_provider_id: int):
    """Deletes a storage provider by ID."""
    return delete_storage_provider(db, storage_provider_id)