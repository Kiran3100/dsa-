from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.database.connection import get_db
from app.schemas.admin.role import RoleCreate, RoleUpdate, RoleResponse
from app.admin_gateway.api.v1.services.roles_service import (
    create_role_service,
    get_roles_service,
    update_role_service,
    delete_role_service,
)

router = APIRouter()


@router.post("/", response_model=RoleResponse)
def add_role(data: RoleCreate, db: Session = Depends(get_db)):
    return create_role_service(db, data)


@router.get("/", response_model=List[RoleResponse])
def list_roles(db: Session = Depends(get_db)):
    return get_roles_service(db)


@router.put("/{role_id}", response_model=RoleResponse)
def edit_role(role_id: int, data: RoleUpdate, db: Session = Depends(get_db)):
    return update_role_service(db, role_id, data)


@router.delete("/{role_id}")
def remove_role(role_id: int, db: Session = Depends(get_db)):
    return delete_role_service(db, role_id)
