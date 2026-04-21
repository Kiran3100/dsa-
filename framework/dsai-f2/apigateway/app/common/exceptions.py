from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppException(Exception):
    def __init__(self, message: str, status_code: int = 400, error_code: str = None):
        self.message     = message
        self.status_code = status_code
        self.error_code  = error_code


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, status_code=401, error_code="UNAUTHORIZED")


class ForbiddenException(AppException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, status_code=403, error_code="FORBIDDEN")


class NotFoundException(AppException):
    def __init__(self, message: str = "Not found"):
        super().__init__(message, status_code=404, error_code="NOT_FOUND")


class ConflictException(AppException):
    def __init__(self, message: str = "Conflict"):
        super().__init__(message, status_code=409, error_code="CONFLICT")


class BadRequestException(AppException):
    def __init__(self, message: str = "Bad request"):
        super().__init__(message, status_code=400, error_code="BAD_REQUEST")


def register_exception_handlers(app: FastAPI):
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success":    False,
                "message":    exc.message,
                "error_code": exc.error_code,
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "success":    False,
                "message":    "Internal server error",
                "error_code": "INTERNAL_ERROR",
            },
        )
