"""
FastAPI dependency functions.
Uses get_operations() from factory — DB-agnostic.
"""
import json
from fastapi import Request, Depends, Form, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from app.auth.authorization import verify_token
from app.common.exceptions import UnauthorizedException
from app.database.connection import get_db
from app.models.user import User
from app.config.settings import get_settings
from app.utils.logger import get_logger
from app.database.operations.validate_request import validate_tenant_and_user

settings = get_settings()

logger = get_logger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/admin/api/v1/auth/login")

# ── Admin dependencies ──

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")

        if email is None:
            raise HTTPException(status_code=401, detail="Invalid token")

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = db.query(User).filter(User.email == email).first()

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    return user


def require_admin(request: Request) -> dict:    
    """Verifies JWT and ensures role is admin."""
    token   = request.headers.get("Authorization", "")
    payload = verify_token(token)
    if payload.get("role") != "admin":
        raise UnauthorizedException("Admin role required")
    return payload


# ── Public dependencies ──

async def validate_public_request(
    payload: str      = Form(...),
    db:      Session  = Depends(get_db),
) -> dict:
    Validates tenant + user + API key from inside the JSON payload.
    Uses get_operations() — works with any DB_TYPE.
    """
    try:
        parsed = json.loads(payload)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    try:
        tenant   = parsed["user_info"]["identity"]["tenant_id"]
        username = parsed["user_info"]["identity"]["user_id"]
        api_key  = parsed["user_info"]["auth"]["api_key"]
    except KeyError as e:
        raise HTTPException(status_code=400, detail=f"Missing required field: {e}")

    if not api_key:
        raise HTTPException(status_code=401, detail="API key is required")

    
    identity = validate_tenant_and_user(db, tenant, username, api_key)
    
    if not identity:
        logger.warning(f"Validation failed: tenant={tenant}, user={username}")
        raise HTTPException(status_code=401, detail="Invalid tenant, user or API key")

    logger.info(f"Request validated: tenant={tenant}, customer_id={identity['customer_id']}")
    return identity