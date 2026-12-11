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


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database schema and seed simulated data on startup."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_notifications(db)
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Standalone Notification API prototype to list and mark notifications read per user.",
        lifespan=lifespan,
    )
    register_exception_handlers(app)
    app.include_router(notifications_router)

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    def health_check(
        db: Session = Depends(get_db),
        cfg: Settings = Depends(get_settings),
    ) -> HealthResponse:
        """Verify service and database connectivity."""
        db.execute(text("SELECT 1"))
        return HealthResponse(
            status="ok",
            environment=cfg.app_env,
            database="connected",
        )

    return app


app = create_app()

