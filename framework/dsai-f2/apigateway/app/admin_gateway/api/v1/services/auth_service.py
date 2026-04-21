from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.database.operations.user import authenticate_user
from app.database.operations.token import store_user_token
from app.auth.authorization import create_access_token


def login_user(db: Session, email: str, password: str) -> dict:
    """
    Authenticates user credentials, validates role assignment,
    generates a JWT access token, and persists it to the database.
    """
    user = authenticate_user(db, email, password)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.roles:
        raise HTTPException(status_code=403, detail="User has no assigned role")

    # Assuming one role per user
    role_name = user.roles[0].role_name

    token = create_access_token(
        data={"sub": user.email, "role": role_name}
    )

    store_user_token(db, user.user_id, token)

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": role_name
    }
