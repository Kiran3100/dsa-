# -------------------------------
# File Upload Policies Routes
# -------------------------------

from http.client import HTTPException
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.auth.dependencies import get_current_user
from app.schemas.admin.fileUpload_policies import FileUplaodCreateRequest, FileUplaodCreateResponse
from app.admin_gateway.api.v1.services.fileUpload_Policies_service import (
    create_fileUpload_Policies_service,
    get_fileUpload_PoliciesByCustomerId_service,
    get_fileUpload_PoliciesByPolicyId_service,
    get_all_fileUpload_Policies_service,
    update_fileUpload_Policies_service,
    delete_fileUpload_Policies_service,
)

# Initialize router
router = APIRouter()


# ----------------------------------------
# Create File Upload Policy
# ----------------------------------------
@router.post("/create", response_model=FileUplaodCreateResponse, status_code=status.HTTP_201_CREATED)
def create_File_Uplaod_Policies(
    payload: FileUplaodCreateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Calls service to create a new file upload policy
    return create_fileUpload_Policies_service(db,payload)


# ----------------------------------------
# Get All File Upload Policies
# ----------------------------------------
@router.get("/getAllPolicies",response_model=List[FileUplaodCreateResponse],status_code=status.HTTP_200_OK)
def getAll_FileUpload_Policies(
    db: Session = Depends(get_db),
):
    # Fetch all policies from database
    return get_all_fileUpload_Policies_service(db)


# ----------------------------------------
# Get Policies by Customer ID
# ----------------------------------------
@router.get("/getPoliciesByCustomerId",response_model=List[FileUplaodCreateResponse],status_code=status.HTTP_200_OK)
def get_FileUploadPoliciesByCustomerId(
    db:Session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Fetch policies for the logged-in user's customer_id
    return get_fileUpload_PoliciesByCustomerId_service(db,current_user.customer_id)


# ----------------------------------------
# Get Policy by Policy ID
# ----------------------------------------
@router.get("/getPolicyByPolicyId", response_model=List[FileUplaodCreateResponse],status_code=status.HTTP_200_OK)
def getPolicyByPolicyId(
    policy_id: int,
    db:Session=Depends(get_db),
):
    # Fetch a specific policy using policy_id
    return get_fileUpload_PoliciesByPolicyId_service(db,policy_id)


# ----------------------------------------
# Update Policy by Policy ID
# ----------------------------------------
@router.put("/updatePolicyById/{policyId}", response_model=FileUplaodCreateResponse, status_code=status.HTTP_200_OK)
def updatePolicyById(
    policyId: int,
    payload: FileUplaodCreateRequest,
    db: Session = Depends(get_db),
):
    # Call service to update existing policy
    updated = update_fileUpload_Policies_service(payload, policyId, db)

    # If policy not found, raise error
    if not updated:
        raise HTTPException(status_code=404, detail="Policy not found")

    return updated


# ----------------------------------------
# Delete Policy by Policy ID
# ----------------------------------------
@router.delete("/deletePolicyById", status_code=status.HTTP_200_OK)
def delete_policy_by_id(
    policyId: int,
    db: Session = Depends(get_db)
):
    # Delete policy based on policyId
    return delete_fileUpload_Policies_service(db, policyId)