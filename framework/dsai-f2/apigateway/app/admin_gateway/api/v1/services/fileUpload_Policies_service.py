from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.fileUpload_policies import FileUplaodCreateRequest, FileUplaodCreateResponse
from app.database.operations.fileUpload_Policies import (
    create_fileUpload_Policies,
    get_fileUpload_PoliciesByCustomerId,
    get_fileUpload_PoliciesByPolicyId,
    get_all_fileUpload_Policies,
    update_fileUpload_Policies,
    delete_fileUpload_Policies,
)


def create_fileUpload_Policies_service(db: Session, data: FileUplaodCreateRequest):
    """Creates a new data model scoped to the current user."""
    return create_fileUpload_Policies(db, data,)


def get_fileUpload_PoliciesByCustomerId_service(db: Session, customer_Id: int):
    """Fetches a single Policy by ID."""
    return get_fileUpload_PoliciesByCustomerId(db, customer_Id)

def get_fileUpload_PoliciesByPolicyId_service(db: Session, policy_Id: int):
    """Fetches a single Policy by ID."""
    return get_fileUpload_PoliciesByPolicyId(db, policy_Id)

def  get_all_fileUpload_Policies_service(db: Session):
    """Fetches all data models."""
    return  get_all_fileUpload_Policies(db)


def update_fileUpload_Policies_service(
    data: FileUplaodCreateRequest,
    policy_Id: int,
    db: Session
):
    return update_fileUpload_Policies(data, policy_Id, db)


def delete_fileUpload_Policies_service(db: Session, policy_Id: int):
    """Deletes a data model by ID."""
    return delete_fileUpload_Policies(db, policy_Id)
