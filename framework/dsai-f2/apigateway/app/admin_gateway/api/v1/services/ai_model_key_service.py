from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.user import User
from app.schemas.admin.ai_model_key import AiModelKeyCreate, AiModelKeyUpdate
from app.database.operations.ai_model_key import (
    create_ai_model_key,
    get_ai_model_key,
    get_all_ai_model_keys,
    update_ai_model_key,
    delete_ai_model_key,
)


def create_ai_model_key_service(db: Session, data: AiModelKeyCreate, current_user: User):
    try:
        return create_ai_model_key(db, data, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_ai_model_key_service(db: Session, api_key_id: int, current_user: User):
    try:
        return get_ai_model_key(db, api_key_id, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_all_ai_model_keys_service(db: Session, current_user: User):
    try:
        return get_all_ai_model_keys(db, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def update_ai_model_key_service(db: Session, api_key_id: int, data: AiModelKeyUpdate, current_user: User):
    try:
        return update_ai_model_key(db, api_key_id, data, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def delete_ai_model_key_service(db: Session, api_key_id: int, current_user: User):
    try:
        return delete_ai_model_key(db, api_key_id, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))