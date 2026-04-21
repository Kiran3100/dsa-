from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.onboarding_checklist import OnboardingChecklist
from app.models.user import User


def _check_super_admin(current_user: User):
    """Raises 403 if the current user is not a SUPER_ADMIN."""
    role_names = [role.role_name for role in current_user.roles]
    if "SUPER_ADMIN" not in role_names:
        raise HTTPException(status_code=403, detail="Access restricted to SUPER_ADMIN only")


def get_checklist(db: Session, checklist_id: int, current_user: User):
    _check_super_admin(current_user)

    item = db.query(OnboardingChecklist).filter(
        OnboardingChecklist.checklist_id == checklist_id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")

    return item


def get_all_checklists(db: Session, current_user: User):
    _check_super_admin(current_user)

    return db.query(OnboardingChecklist).all()


def update_checklist(db: Session, checklist_id: int, data, current_user: User):
    _check_super_admin(current_user)

    item = db.query(OnboardingChecklist).filter(
        OnboardingChecklist.checklist_id == checklist_id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")

    for key, value in data.dict(exclude_unset=True).items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)

    return item


def delete_checklist(db: Session, checklist_id: int, current_user: User):
    _check_super_admin(current_user)

    item = db.query(OnboardingChecklist).filter(
        OnboardingChecklist.checklist_id == checklist_id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")

    db.delete(item)
    db.commit()

    return {"message": "Checklist item deleted successfully"}