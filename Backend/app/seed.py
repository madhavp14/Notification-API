# Path :- Backend\app\seed.py

"""Simulated notification dataset seeder for local prototyping and demos."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Notification

# --- Simulated Dataset Builder ---
def build_seed_notifications() -> list[Notification]:
    """Create a realistic simulated dataset across multiple users."""
    now = datetime.now(timezone.utc)  # Base UTC timestamp for relative offsets
    return [
        # --- user_101: mix of read and unread notifications ---
        Notification(
            id="11111111-1111-4111-8111-111111111101",  # Fixed UUID for easy Swagger/Postman testing
            user_id="user_101",
            title="Welcome to the platform",
            message="Your simulated account has been provisioned and is ready to use.",
            type="info",
            is_read=True,
            read_at=now - timedelta(days=1, hours=2),
            created_at=now - timedelta(days=2),
        ),
        Notification(
            id="11111111-1111-4111-8111-111111111102",
            user_id="user_101",
            title="Security alert: new login",
            message="A sign-in was detected from a new browser session.",
            type="alert",
            is_read=False,
            read_at=None,
            created_at=now - timedelta(hours=5),
        ),
        Notification(
            id="11111111-1111-4111-8111-111111111103",
            user_id="user_101",
            title="Weekly summary ready",
            message="Your activity digest for this week is now available.",
            type="reminder",
            is_read=False,
            read_at=None,
            created_at=now - timedelta(hours=1),
        ),
        # --- user_102: separate user to verify strict per-user isolation ---
        Notification(
            id="22222222-2222-4222-8222-222222222201",
            user_id="user_102",
            title="Scheduled maintenance",
            message="Routine maintenance is scheduled for Sunday at 02:00 UTC.",
            type="system",
            is_read=False,
            read_at=None,
            created_at=now - timedelta(hours=3),
        ),
        Notification(
            id="22222222-2222-4222-8222-222222222202",
            user_id="user_102",
            title="Invoice #4082 paid",
            message="Your simulated monthly invoice has been settled.",
            type="info",
            is_read=True,
            read_at=now - timedelta(hours=6),
            created_at=now - timedelta(days=1),
        ),
        # --- user_103: single unread notification ---
        Notification(
            id="33333333-3333-4333-8333-333333333301",
            user_id="user_103",
            title="Password expires soon",
            message="Please rotate your simulated credentials within 7 days.",
            type="reminder",
            is_read=False,
            read_at=None,
            created_at=now - timedelta(minutes=30),
        ),
    ]


# --- Idempotent Database Seeder ---
def seed_notifications(db: Session) -> int:
    """Insert simulated notifications if the table is currently empty.

    Returns the number of inserted rows.
    """
    existing_count = db.scalar(select(func.count()).select_from(Notification)) or 0
    if existing_count > 0:
        return 0  # Skip seeding so existing user read/unread state is never overwritten

    items = build_seed_notifications()
    db.add_all(items)  # Stage all 6 Notification objects in a single batch
    db.commit()        # Persist them to SQLite
    return len(items)