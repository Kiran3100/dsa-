from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.user import User
from app.schemas.admin.ai_model import AiModelCreate, AiModelUpdate
from app.database.operations.ai_model import (
    create_ai_model,
    get_ai_model,
    get_all_ai_models,
    update_ai_model,
    delete_ai_model,
)


def create_ai_model_service(db: Session, data: AiModelCreate, current_user: User):
    try:
        return create_ai_model(db, data, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_ai_model_service(db: Session, ai_model_id: int, current_user: User):
    try:
        return get_ai_model(db, ai_model_id, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_all_ai_models_service(db: Session, current_user: User):
    try:
        return get_all_ai_models(db, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def update_ai_model_service(db: Session, ai_model_id: int, data: AiModelUpdate, current_user: User):
    try:
        return update_ai_model(db, ai_model_id, data, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def delete_ai_model_service(db: Session, ai_model_id: int, current_user: User):
    try:
        return delete_ai_model(db, ai_model_id, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))