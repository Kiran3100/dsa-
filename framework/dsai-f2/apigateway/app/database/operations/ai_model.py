from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.ai_model import AiModel
from app.models.user import User
from app.schemas.admin.ai_model import AiModelCreate, AiModelUpdate


def _check_super_admin(current_user: User):
    """Only SUPER_ADMIN can manage master AI model records."""
    role_names = [role.role_name for role in current_user.roles]
    if "SUPER_ADMIN" not in role_names:
        raise HTTPException(status_code=403, detail="Access restricted to SUPER_ADMIN only")


def create_ai_model(db: Session, data: AiModelCreate, current_user: User):
    _check_super_admin(current_user)

    model = AiModel(
        model_name=data.model_name,
        provider=data.provider,
        model_url=data.model_url,
        modality=data.modality,
        default_version=data.default_version
    )

    db.add(model)
    db.commit()
    db.refresh(model)

    return model


def get_ai_model(db: Session, ai_model_id: int, current_user: User):
    _check_super_admin(current_user)

    model = db.query(AiModel).filter(
        AiModel.ai_model_id == ai_model_id
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="AI model not found")

    return model


def get_all_ai_models(db: Session, current_user: User):
    # _check_super_admin(current_user)

    return db.query(AiModel).all()


def update_ai_model(db: Session, ai_model_id: int, data: AiModelUpdate, current_user: User):
    _check_super_admin(current_user)

    model = db.query(AiModel).filter(
        AiModel.ai_model_id == ai_model_id
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="AI model not found")

    for key, value in data.dict(exclude_unset=True).items():
        setattr(model, key, value)

    db.commit()
    db.refresh(model)

    return model


def delete_ai_model(db: Session, ai_model_id: int, current_user: User):
    _check_super_admin(current_user)

    model = db.query(AiModel).filter(
        AiModel.ai_model_id == ai_model_id
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="AI model not found")

    db.delete(model)
    db.commit()

    return {"message": "AI model deleted successfully"}