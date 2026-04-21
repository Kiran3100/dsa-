from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional
from app.database.connection import get_db
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.schemas.admin.fusion_config import FusionConfigCreate, FusionConfigUpdate, FusionConfigResponse
from app.admin_gateway.api.v1.services.fusion_config_service import (
    create_fusion_config_service,
    get_fusion_config_service,
    get_all_fusion_configs_service,
    update_fusion_config_service,
    delete_fusion_config_service,
)

router = APIRouter()


@router.post("/", response_model= FusionConfigResponse)
def create(
    data: FusionConfigCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_fusion_config_service(db, data, current_user)


@router.get("/{fusion_config_id}", response_model=FusionConfigResponse)
def get_one(
    fusion_config_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_fusion_config_service(db, fusion_config_id)


@router.get("/get-fusion-by-customer-id/{customer_id}", response_model=list[FusionConfigResponse])
def get_all(
    customer_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_all_fusion_configs_service(db, customer_id, current_user)


@router.put("/{fusion_config_id}", response_model=FusionConfigResponse)
def update(
    fusion_config_id: int,
    data: FusionConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_fusion_config_service(db, fusion_config_id, data)


@router.delete("/{fusion_config_id}")
def delete(
    fusion_config_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return delete_fusion_config_service(db, fusion_config_id)
