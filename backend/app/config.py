"""Application configuration for HARVESTIQ backend.

Loads environment variables from project root `.env` or `backend/.env`.
Secrets such as GEMINI_API_KEY and DATA_GOV_IN_API_KEY remain strictly backend-only.
"""
from __future__ import annotations

import os
from pathlib import Path
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
IS_VERCEL = bool(os.environ.get("VERCEL"))
DEFAULT_SQLITE_URL = (
    "sqlite:////tmp/harvestiq.db"
    if IS_VERCEL
    else f"sqlite:///{(BACKEND_DIR / 'harvestiq.db').as_posix()}"
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HARVESTIQ API"
    app_version: str = "1.0.0"
    environment: str = "production" if IS_VERCEL else "development"

    # Operating mode: "demo" or "live"
    data_mode: str = "demo"

    # Database (uses writable /tmp on Vercel serverless when no external DATABASE_URL is set)
    database_url: str = DEFAULT_SQLITE_URL

    # Google Gemini AI (Backend only)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_timeout_seconds: float = 20.0

    # Open Government Data India (Agmarknet)
    data_gov_in_api_key: str = ""
    data_gov_in_resource_id: str = "9ef84268-d588-465a-a308-a864a43d0070"

    # CEDA Agri Market Data API (Ashoka University — non-commercial attribution required)
    ceda_api_key: str = ""

    # Security & Sessions (Backend only - NEVER expose to frontend)
    session_secret: str = ""
    admin_api_key: str = ""

    # OpenStreetMap OSRM Routing
    osrm_base_url: str = "https://router.project-osrm.org"

    # Weather Context (Open-Meteo public API, no key required)
    open_meteo_enabled: bool = True

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000,https://harvestiq-nine.vercel.app"

    # Security / rate limiting
    max_requests_per_minute: int = 120

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def clean_data_mode(self) -> str:
        return (self.data_mode or "demo").strip().lower()

    @property
    def clean_gemini_model(self) -> str:
        return (self.gemini_model or "gemini-2.5-flash").strip()

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key and len(self.gemini_api_key.strip()) >= 10)

    @property
    def datagovin_configured(self) -> bool:
        return bool(self.data_gov_in_api_key and len(self.data_gov_in_api_key.strip()) >= 8)

    @property
    def ceda_configured(self) -> bool:
        return bool(self.ceda_api_key and len(self.ceda_api_key.strip()) >= 8)

    @property
    def admin_configured(self) -> bool:
        return bool(self.admin_api_key and len(self.admin_api_key.strip()) >= 12)

    @property
    def is_postgres(self) -> bool:
        url = (self.database_url or "").strip().lower()
        return url.startswith("postgres://") or url.startswith("postgresql://") or url.startswith("postgresql+")

    @property
    def normalized_database_url(self) -> str:
        url = (self.database_url or DEFAULT_SQLITE_URL).strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg2://", 1)
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()


def reload_settings() -> Settings:
    """Clear cache so updated .env values take effect without restarting the server."""
    get_settings.cache_clear()
    return get_settings()
