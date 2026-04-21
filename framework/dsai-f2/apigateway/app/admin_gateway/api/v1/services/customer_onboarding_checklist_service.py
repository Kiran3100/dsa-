from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.customer_onboarding_checklist import CustomerChecklistBulkUpdate
from app.database.operations.customer_onboarding_checklist import (
    get_customer_checklists,
    bulk_update_customer_checklist,
)


def get_customer_checklists_service(db: Session, customer_id: int, current_user: User):
    """Fetches all checklist rows for a particular customer."""
    return get_customer_checklists(db, customer_id, current_user)


def bulk_update_customer_checklist_service(
    db: Session,
    customer_id: int,
    data: CustomerChecklistBulkUpdate,
    current_user: User
):
    """Bulk updates checklist rows for a particular customer."""
    return bulk_update_customer_checklist(db, customer_id, data, current_user)