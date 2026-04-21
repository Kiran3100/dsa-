from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.onboarding_checklist import OnboardingChecklistUpdate
from app.database.operations.onboarding_checklist import (
    get_checklist,
    get_all_checklists,
    update_checklist,
    delete_checklist,
)


def get_checklist_service(db: Session, checklist_id: int, current_user: User):
    """Fetches a single onboarding checklist item by ID. SUPER_ADMIN only."""
    return get_checklist(db, checklist_id, current_user)


def get_all_checklists_service(db: Session, current_user: User):
    """Fetches all onboarding checklist items. SUPER_ADMIN only."""
    return get_all_checklists(db, current_user)


def update_checklist_service(db: Session, checklist_id: int, data: OnboardingChecklistUpdate, current_user: User):
    """Updates an existing onboarding checklist item. SUPER_ADMIN only."""
    return update_checklist(db, checklist_id, data, current_user)


def delete_checklist_service(db: Session, checklist_id: int, current_user: User):
    """Deletes an onboarding checklist item by ID. SUPER_ADMIN only."""
    return delete_checklist(db, checklist_id, current_user)