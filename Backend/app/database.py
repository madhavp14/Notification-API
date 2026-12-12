# Path :- Backend\app\database.py

"""Database engine, session management, and declarative base."""

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

# --- Declarative Base for ORM Models ---
class Base(DeclarativeBase):
    """Base class inherited by all SQLAlchemy ORM models (e.g., Notification)."""

# --- Engine Builder (SQLite & PostgreSQL Compatible) ---
def build_engine(database_url: str | None = None):
    """Create a SQLAlchemy engine configured for SQLite or PostgreSQL."""
    url = database_url or get_settings().database_url
    # SQLite only allows single-thread access by default; FastAPI uses worker threads
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


# --- Shared Engine & Session Factory ---
engine = build_engine()
SessionLocal = sessionmaker(
    autocommit=False,  # Require explicit db.commit() so partial writes don't leak
    autoflush=False,   # Flush changes only when querying or committing
    bind=engine,
)

# --- Per-Request Database Session Dependency ---
def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides one DB session per request and always closes it."""
    db = SessionLocal()
    try:
        yield db       # Hand the session to the route handler
    finally:
        db.close()     # Always release the connection, even if an error occurs
