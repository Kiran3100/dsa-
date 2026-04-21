from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.database.connection import get_db
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.schemas.admin.ai_model import AiModelCreate, AiModelUpdate, AiModelResponse
from app.admin_gateway.api.v1.services.ai_model_service import (
    create_ai_model_service,
    get_ai_model_service,
    get_all_ai_models_service,
    update_ai_model_service,
    delete_ai_model_service,
)

router = APIRouter()


# ──────────────────────────────────────────────
# POST /ai-models/
# Create a new AI model master record.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.post("/", response_model=AiModelResponse)
def create(
    data: AiModelCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return create_ai_model_service(db, data, current_user)


# ──────────────────────────────────────────────
# GET /ai-models/
# Fetch all AI model master records.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.get("/", response_model=List[AiModelResponse])
def get_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_all_ai_models_service(db, current_user)


# ──────────────────────────────────────────────
# GET /ai-models/{ai_model_id}
# Fetch a single AI model by ID.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.get("/{ai_model_id}", response_model=AiModelResponse)
def get_one(
    ai_model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_ai_model_service(db, ai_model_id, current_user)


# ──────────────────────────────────────────────
# PUT /ai-models/{ai_model_id}
# Update an existing AI model record.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.put("/{ai_model_id}", response_model=AiModelResponse)
def update(
    ai_model_id: int,
    data: AiModelUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return update_ai_model_service(db, ai_model_id, data, current_user)


# ──────────────────────────────────────────────
# DELETE /ai-models/{ai_model_id}
# Delete an AI model record.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.delete("/{ai_model_id}")
def delete(
    ai_model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return delete_ai_model_service(db, ai_model_id, current_user)