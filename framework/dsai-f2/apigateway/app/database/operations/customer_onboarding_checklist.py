from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.customer_onboarding_checklist import CustomerOnboardingChecklist
from app.models.user import User
from app.schemas.admin.customer_onboarding_checklist import CustomerChecklistBulkUpdate


def _check_role(current_user: User):
    """Only SUPER_ADMIN or CUSTOMER_ADMIN can update checklist rows."""
    role_names = [role.role_name for role in current_user.roles]
    if "SUPER_ADMIN" not in role_names and "CUSTOMER_ADMIN" not in role_names:
        raise HTTPException(status_code=403, detail="Access restricted to SUPER_ADMIN or CUSTOMER_ADMIN only")
    return role_names


def get_customer_checklists(db: Session, customer_id: int, current_user: User):
    """Fetch all checklist rows for a particular customer."""
    role_names = _check_role(current_user)

    # CUSTOMER_ADMIN can only view their own customer's checklists
    if "SUPER_ADMIN" not in role_names:
        if current_user.customer_id != customer_id:
            raise HTTPException(status_code=403, detail="Not allowed to access another customer's checklist")

    rows = db.query(CustomerOnboardingChecklist).filter(
        CustomerOnboardingChecklist.customer_id == customer_id
    ).all()

    return rows


def bulk_update_customer_checklist(
    db: Session,
    customer_id: int,
    data: CustomerChecklistBulkUpdate,
    current_user: User
):
    """
    Updates multiple customer_onboarding_checklist rows for a given customer.
    Each item in the payload matches one existing row by checklist_id.
    """
    role_names = _check_role(current_user)

    # CUSTOMER_ADMIN can only update their own customer's checklists
    if "SUPER_ADMIN" not in role_names:
        if current_user.customer_id != customer_id:
            raise HTTPException(status_code=403, detail="Not allowed to update another customer's checklist")

    updated_rows = []

    for item in data.items:
        # Find the existing row for this customer + checklist_id
        row = db.query(CustomerOnboardingChecklist).filter(
            CustomerOnboardingChecklist.customer_id == customer_id,
            CustomerOnboardingChecklist.checklist_id == item.checklist_id
        ).first()

        if not row:
            raise HTTPException(
                status_code=404,
                detail=f"Checklist row not found for checklist_id={item.checklist_id} and customer_id={customer_id}"
            )

        # Update only the fields that are passed in the payload
        if item.status is not None:
            row.status = item.status
        if item.completion_percentage is not None:
            row.completion_percentage = item.completion_percentage

        updated_rows.append(row)

    db.commit()

    # Refresh all updated rows
    for row in updated_rows:
        db.refresh(row)

    return updated_rows