# Path :- Backend\app\main.py

"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.errors import register_exception_handlers
from app.routes import router as notifications_router
from app.schemas import HealthResponse
from app.seed import seed_notifications


# --- Application Startup / Shutdown Lifecycle ---
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database tables and seed simulated data once on startup."""
    Base.metadata.create_all(bind=engine)  # Create tables if they do not exist yet
    with SessionLocal() as db:
        seed_notifications(db)             # Idempotent seed (only inserts if table is empty)
    yield                                  # App serves requests while paused here


# --- Application Factory ---
def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Standalone Notification API prototype to list and mark notifications read per user.",
        lifespan=lifespan,
    )

    register_exception_handlers(app)       # Attach uniform JSON error handlers
    app.include_router(notifications_router)  # Mount /api/v1 notification routes

    # --- Root Landing Endpoint (Helps reviewers & Render health probes) ---
    @app.get("/", include_in_schema=False)
    def root(cfg: Settings = Depends(get_settings)) -> dict[str, str]:
        """Return service metadata and links to interactive docs and health check."""
        return {
            "service": cfg.app_name,
            "status": "running",
            "docs": "/docs",
            "health": "/health",
        }

    # --- Public Health Check Endpoint (No API Key Required) ---
    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    def health_check(
        db: Session = Depends(get_db),
        cfg: Settings = Depends(get_settings),
    ) -> HealthResponse:
        """Verify service status and database connectivity."""
        db.execute(text("SELECT 1"))       # Lightweight query to confirm DB is reachable
        return HealthResponse(
            status="ok",
            environment=cfg.app_env,
            database="connected",
        )

    return app


# ASGI app object imported by Uvicorn (`uvicorn app.main:app --reload`)
app = create_app()
