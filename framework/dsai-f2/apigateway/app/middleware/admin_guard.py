from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from fastapi import Request
from app.auth.authorization import verify_token
from app.utils.logger import get_logger

logger = get_logger(__name__)

ADMIN_PREFIX = "/admin"

# Admin routes that skip token check
ADMIN_WHITELIST = [
    "/admin/api/v1/auth/register",
    "/admin/api/v1/auth/login",
    "/admin/api/v1/health",
]


class AdminGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Only applies to admin routes
        if not path.startswith(ADMIN_PREFIX):
            return await call_next(request)

        # Skip whitelist
        if path in ADMIN_WHITELIST:
            return await call_next(request)

        # Check Authorization header
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            logger.warning(f"Admin route accessed without token: {path}")
            return JSONResponse(status_code=401,
                content={"success": False, "message": "Missing or invalid Authorization header"})

        try:
            payload = verify_token(auth_header)
        except Exception:
            logger.warning(f"Invalid token on admin route: {path}")
            return JSONResponse(status_code=401,
                content={"success": False, "message": "Invalid or expired token"})

        # Role check
        if payload.get("role") != "admin":
            logger.warning(f"Non-admin tried admin route: {path}, role={payload.get('role')}")
            return JSONResponse(status_code=403,
                content={"success": False, "message": "Access forbidden. Admin role required."})

        # Inject user context
        request.state.user_id = payload.get("sub")
        request.state.email   = payload.get("email")
        request.state.role    = payload.get("role")

        logger.info(f"Admin access granted: user={request.state.email}, path={path}")
        return await call_next(request)
