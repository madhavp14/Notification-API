"""Pytest fixtures providing an isolated SQLite database and FastAPI TestClient."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.database import Base, build_engine, get_db
from app.main import create_app
from app.seed import seed_notifications

TEST_API_KEY = "test-secret-api-key"


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    """Provide a TestClient backed by a fresh, seeded temporary SQLite database."""
    db_path = tmp_path / "test_notifications.db"
    test_engine = build_engine(f"sqlite:///{db_path}")
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    Base.metadata.create_all(bind=test_engine)
    with TestingSessionLocal() as db:
        seed_notifications(db)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_get_settings() -> Settings:
        return Settings(
            app_name="Notification API Test",
            app_env="testing",
            database_url=f"sqlite:///{db_path}",
            api_key=TEST_API_KEY,
        )

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    test_engine.dispose()


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    """Return valid authentication headers for test requests."""
    return {"X-API-Key": TEST_API_KEY}

