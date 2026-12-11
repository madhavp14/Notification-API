"""API key authentication dependency using environment-configured secrets."""

import hmac

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader

from app.config import Settings, get_settings
from app.errors import AppError

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(
    api_key: str | None = Security(api_key_header),
    settings: Settings = Depends(get_settings),
) -> str:
    """Validate the X-API-Key header against the configured API_KEY secret."""
    if not api_key or not hmac.compare_digest(api_key, settings.api_key):
        raise AppError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Missing or invalid X-API-Key header.",
        )
    return api_key

