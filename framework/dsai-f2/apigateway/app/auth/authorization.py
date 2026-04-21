"""

This module provides functions to create and verify JSON Web Tokens (JWT) for
authentication and authorization purposes. It handles the generation of access
and refresh tokens with configurable expiration times, and validates tokens
on incoming requests.

Functions:
    create_access_token: Creates a short-lived access token for API authentication.
    create_refresh_token: Creates a long-lived refresh token for obtaining new access tokens.
    verify_token: Validates and decodes a JWT token, extracting its payload.

Raises:
    UnauthorizedException: Raised when token verification fails or token is expired.

    Create a short-lived JWT access token.
    
    Generates an access token with a configurable expiration time (in minutes).
    The token is encoded with the application's secret key using the specified algorithm.
    
    Args:
        data (dict): Dictionary containing claims to encode in the token (e.g., user_id, username).
    
    Returns:
        str: Encoded JWT access token string.

    Create a long-lived JWT refresh token.
    
    Generates a refresh token with a configurable expiration time (in days).
    The token is encoded with the application's secret key using the specified algorithm.
    Refresh tokens are used to issue new access tokens without requiring user re-authentication.
    
    Args:
        data (dict): Dictionary containing claims to encode in the token (e.g., user_id).
    
    Returns:
        str: Encoded JWT refresh token string.

    Verify and decode a JWT token.
    
    Validates the provided JWT token by verifying its signature and expiration.
    Handles optional "Bearer " prefix in token string. Extracts and returns the token payload.
    
    Args:
        token (str): JWT token string, optionally prefixed with "Bearer ".
    
    Returns:
        dict: Decoded token payload containing all claims.
    
    Raises:
        UnauthorizedException: If the token is invalid, tampered with, or expired.
JWT token creation and verification — used by admin gateway.
"""
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from app.config.settings import get_settings
from app.common.exceptions import UnauthorizedException

settings = get_settings()


def create_access_token(data: dict) -> str:
    payload = data.copy()
    expire  = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES*48)
    payload.update({"exp": expire, "type": "access"})
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)



def create_refresh_token(data: dict) -> str:
    payload = data.copy()
    expire  = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload.update({"exp": expire, "type": "refresh"})
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_token(token: str) -> dict:
    try:
        if token and token.startswith("Bearer "):
            token = token.split(" ")[1]
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        raise UnauthorizedException("Invalid or expired token")
