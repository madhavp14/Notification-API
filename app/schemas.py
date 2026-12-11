"""Pydantic v2 schemas for requests, responses, and consistent error envelopes."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NotificationType(str, Enum):
    """Supported notification categories."""

    INFO = "info"
    ALERT = "alert"
    SYSTEM = "system"
    REMINDER = "reminder"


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

    model_config = ConfigDict(from_attributes=True)


class NotificationListResponse(BaseModel):
    """Paginated list of notifications for a single user."""

    user_id: str
    total: int = Field(ge=0, description="Total notifications matching the filter.")
    unread_count: int = Field(ge=0, description="Total unread notifications for this user.")
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)
    items: list[NotificationOut]


class MarkReadResponse(BaseModel):
    """Response returned after marking a single notification as read."""

    notification: NotificationOut
    already_read: bool = Field(
        description="True if the notification was already marked read before this request."
    )
    message: str


class MarkAllReadResponse(BaseModel):
    """Response returned after marking all unread notifications for a user as read."""

    user_id: str
    updated_count: int = Field(ge=0)
    message: str


class ErrorDetail(BaseModel):
    """Structured error payload inside ErrorEnvelope."""

    code: str
    message: str
    details: list[dict[str, Any]] = Field(default_factory=list)


class ErrorEnvelope(BaseModel):
    """Consistent error response returned for all 4xx/5xx failures."""

    error: ErrorDetail


class HealthResponse(BaseModel):
    """Service health check response."""

    status: str
    environment: str
    database: str

