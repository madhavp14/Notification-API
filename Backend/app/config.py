# Path :- Backend\app\config.py

"""Environment-backed application configuration."""

from functools import lru_cache  # Caches Settings() so .env is only read once
from pydantic_settings import BaseSettings, SettingsConfigDict

# --- Environment-Backed Settings Schema ---
class Settings(BaseSettings):
    """Application settings loaded from OS env vars or a local .env file.

    Priority order: OS environment variable -> .env file -> default value below.
    """

    # --- Core Application & Security Settings ---
    app_name: str = "Notification API"
    app_env: str = "development"
    database_url: str = "sqlite:///./notifications.db"  # Swap to postgresql://... for Postgres
    api_key: str = "dev-local-api-key"                  # Overridden by API_KEY in .env

    # --- Pydantic Settings Loader Configuration ---
    model_config = SettingsConfigDict(
        env_file=".env",           # Load variables from .env in working directory
        env_file_encoding="utf-8", # Decode .env safely as UTF-8
        extra="ignore",            # Ignore unrelated env vars instead of failing
    )

# --- Cached Settings Provider ---
@lru_cache  # Memoize the Settings instance across requests (overridable in tests)
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()
