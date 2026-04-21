from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.database.connection import get_db
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.schemas.admin.onboarding_checklist import (
    OnboardingChecklistUpdate,
    OnboardingChecklistResponse,
)
from app.admin_gateway.api.v1.services.onboarding_checklist_service import (
    get_checklist_service,
    get_all_checklists_service,
    update_checklist_service,
    delete_checklist_service,
)

router = APIRouter()


# ──────────────────────────────────────────────
# GET /onboarding-checklist/
# Fetch all master onboarding checklist items.
# These are the template rows seeded by admin,
# used to auto-populate customer_onboarding_checklist on customer registration.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.get("/", response_model=List[OnboardingChecklistResponse])
def get_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_all_checklists_service(db, current_user)


# ──────────────────────────────────────────────
# GET /onboarding-checklist/{checklist_id}
# Fetch a single master onboarding checklist item by its ID.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.get("/{checklist_id}", response_model=OnboardingChecklistResponse)
def get_one(
    checklist_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_checklist_service(db, checklist_id, current_user)


# ──────────────────────────────────────────────
# PUT /onboarding-checklist/{checklist_id}
# Update a master onboarding checklist item (name, description, category, is_mandatory).
# Changes here do NOT affect already-assigned customer checklist rows.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.put("/{checklist_id}", response_model=OnboardingChecklistResponse)
def update(
    checklist_id: int,
    data: OnboardingChecklistUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return update_checklist_service(db, checklist_id, data, current_user)


# ──────────────────────────────────────────────
# DELETE /onboarding-checklist/{checklist_id}
# Delete a master onboarding checklist item by its ID.
# Access: SUPER_ADMIN only
# ──────────────────────────────────────────────
@router.delete("/{checklist_id}")
def delete(
    checklist_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return delete_checklist_service(db, checklist_id, current_user)