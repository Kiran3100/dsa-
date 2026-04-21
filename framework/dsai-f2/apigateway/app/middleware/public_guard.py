"""
Public gateway middleware.
Since API key is inside the request body (not header),
middleware only handles IP-based rate limiting.
Full API key + tenant + user validation is done in Depends() at route level.
"""
import time
from collections import defaultdict
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from fastapi import Request
from app.utils.logger import get_logger

logger = get_logger(__name__)

PUBLIC_PREFIX = "/public"

PUBLIC_WHITELIST = [
    "/public/api/v1/health",
]

# In-memory IP rate limiter — replace with Redis in production
ip_rate_store: dict = defaultdict(list)
RATE_LIMIT_MAX    = 200   # requests per IP
RATE_LIMIT_WINDOW = 60    # seconds


def is_rate_limited(client_ip: str) -> bool:
    now          = time.time()
    window_start = now - RATE_LIMIT_WINDOW
    ip_rate_store[client_ip] = [
        ts for ts in ip_rate_store[client_ip] if ts > window_start
    ]
    if len(ip_rate_store[client_ip]) >= RATE_LIMIT_MAX:
        return True
    ip_rate_store[client_ip].append(now)
    return False


class PublicGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Only applies to public routes
        if not path.startswith(PUBLIC_PREFIX):
            return await call_next(request)

        # Skip whitelist
        if path in PUBLIC_WHITELIST:
            return await call_next(request)

        # IP-based rate limiting
        client_ip = request.client.host if request.client else "unknown"
        if is_rate_limited(client_ip):
            logger.warning(f"Rate limit exceeded: ip={client_ip}, path={path}")
            return JSONResponse(
                status_code=429,
                content={"success": False, "message": "Too many requests. Please slow down."},
            )

        logger.info(f"Public request: ip={client_ip}, path={path}")
        return await call_next(request)
