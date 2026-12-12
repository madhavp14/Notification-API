# Path :- Backend\app\schemas.py

"""Pydantic v2 schemas for requests, responses, and consistent error envelopes."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# --- Notification Category Enum ---
class NotificationType(str, Enum):
    """Allowed notification categories (validated automatically in query params & responses)."""

    INFO = "info"
    ALERT = "alert"
    SYSTEM = "system"
    REMINDER = "reminder"


# --- Core Notification Output Schema ---
class NotificationOut(BaseModel):
    """Serialized notification returned by the API."""

    id: str
    user_id: str
    title: str
    message: str
    type: NotificationType
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime

    # Allows Pydantic to read attributes directly from SQLAlchemy ORM objects
    model_config = ConfigDict(from_attributes=True)


# --- Endpoint Response Schemas ---
class NotificationListResponse(BaseModel):
    """Paginated list of notifications for a single user."""

    user_id: str
    total: int = Field(ge=0, description="Total notifications matching the filter.")
    unread_count: int = Field(ge=0, description="Total unread notifications for this user.")
    limit: int = Field(ge=1, le=100)  # Enforce valid page size bounds
    offset: int = Field(ge=0)
    items: list[NotificationOut]

# --- Single Mark-Read Response ---
class MarkReadResponse(BaseModel):
    """Response returned after marking a single notification as read."""

    notification: NotificationOut  # Updated notification record
    already_read: bool = Field(
        description="True if the notification was already marked read before this request."
    )
    message: str                   # Human-readable status summary

# --- Bulk Mark-All-Read Response ---
class MarkAllReadResponse(BaseModel):
    """Response returned after marking all unread notifications for a user as read."""

    user_id: str
    updated_count: int = Field(ge=0)  # Number of rows transitioned from unread -> read
    message: str


# --- Uniform Error Response Schemas ---
class ErrorDetail(BaseModel):
    """Structured error payload inside ErrorEnvelope."""

    code: str     # Machine-readable error code (e.g. UNAUTHORIZED, NOTIFICATION_NOT_FOUND)
    message: str  # Human-readable error summary
    details: list[dict[str, Any]] = Field(default_factory=list)  # Fresh list per instance

# --- Top-Level Error Wrapper ---
class ErrorEnvelope(BaseModel):
    """Consistent error response returned for all 4xx/5xx failures."""

    error: ErrorDetail  # Top-level wrapper key: {"error": {...}}


# --- Health Check Schema ---
class HealthResponse(BaseModel):
    """Service health check response."""

    status: str       # "ok" when API is healthy
    environment: str  # Active APP_ENV (development / testing / production)
    database: str     # "connected" when SELECT 1 succeeds
