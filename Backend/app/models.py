# Path :- Backend\app\models.py

"""SQLAlchemy ORM models for the Notification API."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, DateTime, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

# --- UTC Timestamp Helper ---
def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


# --- Notification Table ORM Model ---
class Notification(Base):
    """Persistent notification record belonging to a specific user."""

    __tablename__ = "notifications"
    __table_args__ = (
        # Composite index speeds up per-user listing, unread filtering, and sorting
        Index("ix_notifications_user_read_created", "user_id", "is_read", "created_at"),
    )

    # --- Primary Key & Ownership ---
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),  # Auto-generate UUID string if not supplied
    )
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # --- Notification Content ---
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False, default="info")

    # --- Read State & Timestamps ---
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,  # Function reference (no parentheses) so it runs per new row
    )