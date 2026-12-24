"""
Central configuration — loads environment variables and exposes them
as a single `settings` object throughout the app.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ---------- App ----------
    APP_NAME: str = "ResearchAtlas"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # ---------- Security ----------
    SECRET_KEY: str = "insecure-default-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    # ---------- MongoDB ----------
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "research_atlas"

    # ---------- External APIs ----------
    SERPAPI_KEY: str = ""
    SCOPUS_API_KEY: str = ""
    WOS_API_KEY: str = ""

    # ---------- CORS ----------
    FRONTEND_URL: str = "http://localhost:5173"
    
    # ---------- Email domain restriction ----------
    # Only users with emails ending in "@<this>" can register or log in.
    # Set to empty string to disable the restriction.
    ALLOWED_EMAIL_DOMAIN: str = "raisoni.net"
    
    # ---------- Crossref polite-pool contact ----------
    CROSSREF_EMAIL: str = "admin@raisoni.net"
    
    # ---------- Email / SMTP ----------
    EMAIL_ENABLED: bool = False
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_NAME: str = "Research Atlas"
    SMTP_FROM_EMAIL: str = ""
    SMTP_TLS: bool = True

    # ---------- Notification behavior ----------
    EMAIL_RATE_LIMIT_PER_HOUR: int = 5
    NOTIFICATION_TTL_DAYS: int = 60
    
    # ---------- Scan / Scheduler ----------
    SCAN_ENABLED: bool = True
    QUOTA_ORCID_DAILY: int = 500
    QUOTA_SCOPUS_DAILY: int = 1000
    QUOTA_GS_WEEKLY: int = 300
    QUOTA_WOS_WEEKLY: int = 45
    QUOTA_RESERVE_PCT: float = 0.1

    # Pydantic v2 config
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Cached settings loader — reads .env only once."""
    return Settings()


settings = get_settings()