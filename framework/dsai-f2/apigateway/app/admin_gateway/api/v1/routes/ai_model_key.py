from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.database.connection import get_db
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.schemas.admin.ai_model_key import AiModelKeyCreate, AiModelKeyUpdate, AiModelKeyResponse
from app.admin_gateway.api.v1.services.ai_model_key_service import (
    create_ai_model_key_service,
    get_ai_model_key_service,
    get_all_ai_model_keys_service,
    update_ai_model_key_service,
    delete_ai_model_key_service,
)

router = APIRouter()


# ──────────────────────────────────────────────
# POST /ai-model-keys/
# Create a new API key for an AI model scoped to a customer.
# SUPER_ADMIN: must pass customer_id in payload.
# CUSTOMER_ADMIN: customer_id auto-resolved from token.
# ──────────────────────────────────────────────
@router.post("/", response_model=AiModelKeyResponse)
def create(
    data: AiModelKeyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return create_ai_model_key_service(db, data, current_user)


# ──────────────────────────────────────────────
# GET /ai-model-keys/
# Fetch all AI model keys.
# SUPER_ADMIN: sees all keys across all customers.
# CUSTOMER_ADMIN: sees only their own customer's keys.
# ──────────────────────────────────────────────
@router.get("/", response_model=List[AiModelKeyResponse])
def get_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_all_ai_model_keys_service(db, current_user)


# ──────────────────────────────────────────────
# GET /ai-model-keys/{api_key_id}
# Fetch a single AI model key by ID.
# CUSTOMER_ADMIN: restricted to their own customer's keys.
# ──────────────────────────────────────────────
@router.get("/{api_key_id}", response_model=AiModelKeyResponse)
def get_one(
    api_key_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_ai_model_key_service(db, api_key_id, current_user)


# ──────────────────────────────────────────────
# PUT /ai-model-keys/{api_key_id}
# Update an existing AI model key.
# CUSTOMER_ADMIN: restricted to their own customer's keys.
# ──────────────────────────────────────────────
@router.put("/{api_key_id}", response_model=AiModelKeyResponse)
def update(
    api_key_id: int,
    data: AiModelKeyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return update_ai_model_key_service(db, api_key_id, data, current_user)


# ──────────────────────────────────────────────
# DELETE /ai-model-keys/{api_key_id}
# Delete an AI model key.
# CUSTOMER_ADMIN: restricted to their own customer's keys.
# ──────────────────────────────────────────────
@router.delete("/{api_key_id}")
def delete(
    api_key_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return delete_ai_model_key_service(db, api_key_id, current_user)