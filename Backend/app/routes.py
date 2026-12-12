# Path :- Backend\app\routes.py

"""API routes for listing and marking notifications as read per user."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.auth import require_api_key
from app.database import get_db
from app.errors import AppError
from app.models import Notification, utc_now
from app.schemas import (
    ErrorEnvelope,
    MarkAllReadResponse,
    MarkReadResponse,
    NotificationListResponse,
    NotificationOut,
    NotificationType,
)

# --- Router Configuration (All routes require X-API-Key) ---
router = APIRouter(
    prefix="/api/v1",
    tags=["Notifications"],
    dependencies=[Depends(require_api_key)],  # Enforce API key on every route in this router
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid API key"},
        422: {"model": ErrorEnvelope, "description": "Validation error"},
    },
)

# --- Reusable Validated Path Parameters ---
UserIdPath = Annotated[
    str,
    Path(
        min_length=1,
        max_length=64,
        pattern=r"^[a-zA-Z0-9_-]+$",  # Prevent special characters / injection in user_id
        description="Identifier of the user owning the notifications.",
        examples=["user_101"],
    ),
]

NotificationIdPath = Annotated[
    str,
    Path(
        min_length=1,
        max_length=64,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Unique identifier of the notification.",
        examples=["11111111-1111-4111-8111-111111111102"],
    ),
]


# --- 1) List Notifications Per User ---
@router.get(
    "/users/{user_id}/notifications",
    response_model=NotificationListResponse,
    summary="List notifications for a user",
)
def list_user_notifications(
    user_id: UserIdPath,
    is_read: bool | None = Query(
        default=None,
        description="Filter by read status (true for read, false for unread).",
    ),
    type: NotificationType | None = Query(
        default=None,
        description="Filter by notification category.",
    ),
    limit: int = Query(default=20, ge=1, le=100, description="Max items per page."),
    offset: int = Query(default=0, ge=0, description="Number of items to skip."),
    db: Session = Depends(get_db),
) -> NotificationListResponse:
    """Return paginated notifications belonging to the given user."""
    # Always scope queries to the requested user_id first
    filters = [Notification.user_id == user_id]
    if is_read is not None:
        filters.append(Notification.is_read == is_read)
    if type is not None:
        filters.append(Notification.type == type.value)

    # Count matching items (for pagination) and overall unread items for this user
    total = db.scalar(select(func.count()).select_from(Notification).where(*filters)) or 0
    unread_count = (
        db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
        )
        or 0
    )

    # Fetch newest notifications first, with id as deterministic tie-breaker
    rows = db.scalars(
        select(Notification)
        .where(*filters)
        .order_by(Notification.created_at.desc(), Notification.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()

    return NotificationListResponse(
        user_id=user_id,
        total=total,
        unread_count=unread_count,
        limit=limit,
        offset=offset,
        items=[NotificationOut.model_validate(row) for row in rows],
    )


# --- 2) Mark Single Notification as Read (Idempotent + User-Isolated) ---
@router.patch(
    "/users/{user_id}/notifications/{notification_id}/read",
    response_model=MarkReadResponse,
    summary="Mark a single notification as read",
    responses={
        404: {"model": ErrorEnvelope, "description": "Notification not found for user"},
    },
)
def mark_notification_read(
    user_id: UserIdPath,
    notification_id: NotificationIdPath,
    db: Session = Depends(get_db),
) -> MarkReadResponse:
    """Mark a specific notification as read for its owner.

    Enforces per-user ownership and is idempotent on repeated calls:
    if already read, the existing `read_at` timestamp is preserved.
    """
    # Filter by BOTH id and user_id so users cannot read/modify another user's notification
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
    )
    if notification is None:
        raise AppError(
            status_code=404,
            code="NOTIFICATION_NOT_FOUND",
            message=f"Notification '{notification_id}' was not found for user '{user_id}'.",
        )

    # Idempotency: return 200 OK without overwriting the original read_at timestamp
    if notification.is_read:
        return MarkReadResponse(
            notification=NotificationOut.model_validate(notification),
            already_read=True,
            message="Notification was already marked as read.",
        )

    notification.is_read = True
    notification.read_at = utc_now()
    db.commit()             # Persist changes to SQLite
    db.refresh(notification)  # Reload final DB state before serializing

    return MarkReadResponse(
        notification=NotificationOut.model_validate(notification),
        already_read=False,
        message="Notification marked as read.",
    )


# --- 3) Bulk Mark All Unread Notifications as Read ---
@router.patch(
    "/users/{user_id}/notifications/read-all",
    response_model=MarkAllReadResponse,
    summary="Mark all unread notifications for a user as read",
)
def mark_all_notifications_read(
    user_id: UserIdPath,
    db: Session = Depends(get_db),
) -> MarkAllReadResponse:
    """Mark every unread notification belonging to `user_id` as read."""
    now = utc_now()
    # Single SQL UPDATE statement for efficiency (only updates unread rows for this user)
    result = db.execute(
        update(Notification)
        .where(Notification.user_id == user_id, Notification.is_read.is_(False))
        .values(is_read=True, read_at=now)
    )
    db.commit()
    updated_count = int(result.rowcount or 0)
    return MarkAllReadResponse(
        user_id=user_id,
        updated_count=updated_count,
        message=(
            f"Marked {updated_count} notification(s) as read."
            if updated_count > 0
            else "No unread notifications to update."
        ),
    )
