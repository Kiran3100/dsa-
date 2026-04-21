from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.schemas.admin.storage_provider import (
    StorageProviderCreate,
    StorageProviderUpdate,
    StorageProviderResponse
)
from app.admin_gateway.api.v1.services.storage_provider_service import (
    create_storage_provider_service,
    get_storage_provider_service,
    get_all_storage_providers_service,
    update_storage_provider_service,
    delete_storage_provider_service,
)

#here we are creating a router for storage_provider
router = APIRouter()


#here we are creating post API routes for storage_provider
@router.post("/", response_model=StorageProviderResponse)
def create(
    data: StorageProviderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return create_storage_provider_service(db, data, current_user)


#here we are creating get API using ID routes for storage_provider
@router.get("/{storage_provider_id}", response_model=StorageProviderResponse)
def get_one(
    storage_provider_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_storage_provider_service(db, storage_provider_id)


#here we are creating getAll API routes for storage_provider
@router.get("/", response_model=list[StorageProviderResponse])
def get_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_all_storage_providers_service(db)


#here we are creating put API routes for storage_provider
@router.put("/{storage_provider_id}", response_model=StorageProviderResponse)
def update(
    storage_provider_id: int,
    data: StorageProviderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return update_storage_provider_service(db, storage_provider_id, data)


#here we are creating delete API routes for storage_provider
@router.delete("/{storage_provider_id}")
def delete(
    storage_provider_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return delete_storage_provider_service(db, storage_provider_id)