from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.schemas.admin.licenses import LicenseCreateRequest, LicenseResponse
from app.database.connection import get_db
from app.auth.dependencies import get_current_user
from app.admin_gateway.api.v1.services.licenses_service import (
    create_licenses_service,
    get_licensesByLicenseId_service,
    get_all_licenses_service,
    update_licenses_service,
    delete_licenses_service,
)

router = APIRouter()

@router.post("/addLicense",response_model=LicenseResponse, status_code=status.HTTP_201_CREATED)
def createLicense(
        payload:LicenseCreateRequest,
        db:Session=Depends(get_db),
        current_user=Depends(get_current_user)
):
    return create_licenses_service(db,payload,current_user.customer_id)

@router.get("/getLicenseById",response_model=LicenseResponse, status_code=status.HTTP_200_OK)
def getLicenseById(
    license_Id : int,
    db:Session=Depends(get_db)
):
    return get_licensesByLicenseId_service(db, license_Id)

@router.get("/getAllLicense",response_model=List[LicenseResponse],status_code=status.HTTP_200_OK)
def getAllLicenses(
    db:Session=Depends(get_db)
):
    return get_all_licenses_service(db)

@router.put("/updateLicenseById",response_model=LicenseResponse,status_code=status.HTTP_200_OK)
def updateLicenseById(
    payload:LicenseCreateRequest,
    license_Id:int,
    db:Session=Depends(get_db)
):
    return update_licenses_service(db, license_Id, payload)

@router.delete("/deleteLicenseById",status_code=status.HTTP_200_OK)
def deleteLicenseById(
    license_Id:int,
    db:Session=Depends(get_db)
):
    return delete_licenses_service(db, license_Id)
