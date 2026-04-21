from sqlalchemy.orm import Session

from app.schemas.admin.role import RoleCreate, RoleUpdate
from app.database.operations.role import (
    create_role,
    get_roles,
    update_role,
    delete_role,
)


def create_role_service(db: Session, data: RoleCreate):
    """Creates a new role."""
    return create_role(db, data)


def get_roles_service(db: Session):
    """Fetches all roles."""
    return get_roles(db)


def update_role_service(db: Session, role_id: int, data: RoleUpdate):
    """Updates an existing role."""
    return update_role(db, role_id, data)


def delete_role_service(db: Session, role_id: int):
    """Deletes a role by ID."""
    return delete_role(db, role_id)
