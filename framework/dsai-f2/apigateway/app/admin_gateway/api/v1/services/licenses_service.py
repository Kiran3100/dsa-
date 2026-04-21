from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.licenses import LicenseCreateRequest
from app.database.operations.licenses import (
    create_licenses,
    get_licensesByLicenseId,
    get_all_licenses,
    update_licenses,
    delete_licenses,
)


def create_licenses_service(db: Session, data: LicenseCreateRequest, current_user: User):
    """Creates a new data model scoped to the current user."""
    return create_licenses(db, data, current_user)


def get_licensesByLicenseId_service(db: Session, license_Id: int):
    """Fetches a single data model by ID."""
    return get_licensesByLicenseId(license_Id, db)


def get_all_licenses_service(db: Session):
    """Fetches all data models."""
    return get_all_licenses(db)


def update_licenses_service(db: Session, license_Id: int, data: LicenseCreateRequest):
    """Updates an existing data model."""
    return update_licenses(data, db, license_Id)


def delete_licenses_service(db: Session, license_Id: int):
    """Deletes a data model by ID."""
    return delete_licenses(license_Id, db)
