from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.ai_model_key import AiModelKey
from app.models.user import User
from app.schemas.admin.ai_model_key import AiModelKeyCreate, AiModelKeyUpdate


def _resolve_customer_id(current_user: User, data_customer_id: int = None) -> int:
    """
    SUPER_ADMIN must pass customer_id in payload.
    CUSTOMER_ADMIN auto-uses their own customer_id.
    Others are rejected.
    """
    role_names = [role.role_name for role in current_user.roles]

    if "SUPER_ADMIN" in role_names:
        if not data_customer_id:
            raise HTTPException(status_code=400, detail="customer_id required for SUPER_ADMIN")
        return data_customer_id

    elif "CUSTOMER_ADMIN" in role_names:
        return current_user.customer_id

    else:
        raise HTTPException(status_code=403, detail="Unauthorized role")


def create_ai_model_key(db: Session, data: AiModelKeyCreate, current_user: User):
    customer_id = _resolve_customer_id(current_user, data.customer_id)

    key = AiModelKey(
        customer_id=customer_id,
        ai_model_id=data.ai_model_id,
        api_key_encrypted=data.api_key_encrypted,
        is_active=data.is_active,
        scope=data.scope
    )

    db.add(key)
    db.commit()
    db.refresh(key)

    return key


def get_ai_model_key(db: Session, api_key_id: int, current_user: User):
    role_names = [role.role_name for role in current_user.roles]

    key = db.query(AiModelKey).filter(
        AiModelKey.api_key_id == api_key_id
    ).first()

    if not key:
        raise HTTPException(status_code=404, detail="AI model key not found")

    # CUSTOMER_ADMIN can only access their own keys
    if "SUPER_ADMIN" not in role_names:
        if key.customer_id != current_user.customer_id:
            raise HTTPException(status_code=403, detail="Not allowed to access this key")

    return key


def get_all_ai_model_keys(db: Session, current_user: User):
    role_names = [role.role_name for role in current_user.roles]

    if "SUPER_ADMIN" in role_names:
        # SUPER_ADMIN sees all keys across all customers
        return db.query(AiModelKey).all()

    elif "CUSTOMER_ADMIN" in role_names:
        # CUSTOMER_ADMIN sees only their own customer's keys
        return db.query(AiModelKey).filter(
            AiModelKey.customer_id == current_user.customer_id
        ).all()

    else:
        raise HTTPException(status_code=403, detail="Unauthorized role")


def update_ai_model_key(db: Session, api_key_id: int, data: AiModelKeyUpdate, current_user: User):
    role_names = [role.role_name for role in current_user.roles]

    key = db.query(AiModelKey).filter(
        AiModelKey.api_key_id == api_key_id
    ).first()

    if not key:
        raise HTTPException(status_code=404, detail="AI model key not found")

    # CUSTOMER_ADMIN can only update their own keys
    if "SUPER_ADMIN" not in role_names:
        if key.customer_id != current_user.customer_id:
            raise HTTPException(status_code=403, detail="Not allowed to update this key")

    for field, value in data.dict(exclude_unset=True).items():
        setattr(key, field, value)

    db.commit()
    db.refresh(key)

    return key


def delete_ai_model_key(db: Session, api_key_id: int, current_user: User):
    role_names = [role.role_name for role in current_user.roles]

    key = db.query(AiModelKey).filter(
        AiModelKey.api_key_id == api_key_id
    ).first()

    if not key:
        raise HTTPException(status_code=404, detail="AI model key not found")

    # CUSTOMER_ADMIN can only delete their own keys
    if "SUPER_ADMIN" not in role_names:
        if key.customer_id != current_user.customer_id:
            raise HTTPException(status_code=403, detail="Not allowed to delete this key")

    db.delete(key)
    db.commit()

    return {"message": "AI model key deleted successfully"}