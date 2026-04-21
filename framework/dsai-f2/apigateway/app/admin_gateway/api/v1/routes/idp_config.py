from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.schemas.admin.idp_config import IdpConfigCreate, IdpConfigUpdate, IdpConfigResponse
from app.admin_gateway.api.v1.services.idp_config_service import (
    create_idp_config_service,
    get_idp_config_service,
    get_all_idp_configs_service,
    get_idp_configs_by_fusion_id_service,
    update_idp_config_service,
    delete_idp_config_service,
)

router = APIRouter()


@router.post("/", response_model=IdpConfigResponse)
def create(
    data: IdpConfigCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_idp_config_service(db, data, current_user)


@router.get("/", response_model=list[IdpConfigResponse])
def get_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_all_idp_configs_service(db)


# ──────────────────────────────────────────────
# GET /idp-config/by-fusion/{fusion_config_id}
# Fetch all IDP configs for a given fusion config ID.
# SUPER_ADMIN: can access any fusion config's IDPs.
# CUSTOMER_ADMIN: restricted to their own customer's fusion configs.
# ──────────────────────────────────────────────
@router.get("/by-fusion/{fusion_config_id}", response_model=list[IdpConfigResponse])
def get_by_fusion_id(
    fusion_config_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_idp_configs_by_fusion_id_service(db, fusion_config_id, current_user)


@router.get("/{idp_id}", response_model=IdpConfigResponse)
def get_one(
    idp_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_idp_config_service(db, idp_id)


@router.put("/{idp_id}", response_model=IdpConfigResponse)
def update(
    idp_id: int,
    data: IdpConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_idp_config_service(db, idp_id, data)


@router.delete("/{idp_id}")
def delete(
    idp_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return delete_idp_config_service(db, idp_id)