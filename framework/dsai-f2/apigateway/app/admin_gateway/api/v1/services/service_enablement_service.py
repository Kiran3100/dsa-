from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.service_enablement import ServiceCreate, ServiceUpdate
from app.database.operations.service_enablement import (
    create_service,
    get_service,
    get_all_services,
    update_service,
    delete_service,
)


def create_service_service(db: Session, data: ServiceCreate, current_user: User):
    """Creates a new service enablement record for the current user."""
    return create_service(db, data, current_user)


def get_service_service(db: Session, service_id: int):
    """Fetches a single service by ID."""
    return get_service(db, service_id)


def get_all_services_service(db: Session):
    """Fetches all service enablement records."""
    return get_all_services(db)


def update_service_service(db: Session, service_id: int, data: ServiceUpdate):
    """Updates an existing service enablement record."""
    return update_service(db, service_id, data)


def delete_service_service(db: Session, service_id: int):
    """Deletes a service enablement record by ID."""
    return delete_service(db, service_id)
