from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schemas.admin.user import LoginRequest, LoginResponse
from app.database.connection import get_db
from app.admin_gateway.api.v1.services.auth_service import login_user

router = APIRouter()


@router.post("/login", response_model=LoginResponse)
def login(user_data: LoginRequest, db: Session = Depends(get_db)):
    return login_user(db, user_data.email, user_data.password)
