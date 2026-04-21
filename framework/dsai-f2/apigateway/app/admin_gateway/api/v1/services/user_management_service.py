from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.user_management import CreateUserRequest
from app.database.operations.user_management import create_account


def create_user_account_service(db: Session, data: CreateUserRequest, current_user: User):
    """
    Handles business logic for creating a new user account.
    Delegates persistence to the database operations layer.
    """
    return create_account(db, data, current_user)



