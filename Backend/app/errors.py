# Path :- Backend\app\errors.py

"""Consistent application exceptions and FastAPI error handlers."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas import ErrorDetail, ErrorEnvelope

# --- Domain Exception Class (Raised by auth/route logic) ---
class AppError(Exception):
    """Custom exception rendered using the uniform ErrorEnvelope JSON format."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        self.status_code = status_code  # HTTP status code (e.g., 401, 404)
        self.code = code                # Machine-readable code (e.g., NOTIFICATION_NOT_FOUND)
        self.message = message          # Human-readable error summary
        self.details = details or []    # Optional field-level context
        super().__init__(message)


# --- Helper to Build Standardized JSON Error Responses ---
def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    """Wrap error fields into ErrorEnvelope and return a JSONResponse."""
    payload = ErrorEnvelope(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details or [],
        )
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())


# --- Centralized Exception Handler Registration ---
def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent JSON error handlers to the FastAPI application."""

    # 1) Custom domain/auth errors (401 UNAUTHORIZED, 404 NOTIFICATION_NOT_FOUND, etc.)
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return _error_response(exc.status_code, exc.code, exc.message, exc.details)

    # 2) FastAPI/Pydantic request validation errors (422 VALIDATION_ERROR)
    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": err.get("msg", "Invalid value"),
                "type": err.get("type", "validation_error"),
            }
            for err in exc.errors()
        ]
        return _error_response(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            details=details,
        )

    # 3) Built-in Starlette/FastAPI HTTP exceptions (e.g., 404 on unknown URL path)
    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return _error_response(
            status_code=exc.status_code,
            code=f"HTTP_{exc.status_code}",
            message=str(exc.detail),
        )

    # 4) Catch-all for unexpected server errors (500) without leaking stack traces
    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, _exc: Exception) -> JSONResponse:
        return _error_response(
            status_code=500,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal error occurred.",
        )
