from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.admin.user_management import CreateUserRequest, CreateUserResponse
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.admin_gateway.api.v1.services.user_management_service import create_user_account_service

router = APIRouter()


@router.post("/create", response_model=CreateUserResponse)
def create_user_account_api(
    data: CreateUserRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_user_account_service(db, data, current_user)
