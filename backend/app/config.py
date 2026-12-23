import os


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "local-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///hivebox-local.db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    AUTO_CREATE_DB = True
    START_SCHEDULER = True

    SENSEBOX_IDS = [
        value.strip()
        for value in os.getenv("SENSEBOX_IDS", "").split(",")
        if value.strip()
    ]
    SENSEMAP_API_BASE_URL = os.getenv(
        "SENSEMAP_API_BASE_URL", "https://api.opensensemap.org"
    )
    MAX_DATA_AGE_HOURS = int(os.getenv("MAX_DATA_AGE_HOURS", "1"))

    VALKEY_URL = os.getenv("VALKEY_URL", "redis://localhost:6379/0")
    CACHE_KEY = os.getenv("CACHE_KEY", "hivebox:latest")
    CACHE_REFRESH_SECONDS = int(os.getenv("CACHE_REFRESH_SECONDS", "300"))
    CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "900"))
    READINESS_MAX_AGE_SECONDS = int(os.getenv("READINESS_MAX_AGE_SECONDS", "600"))
    APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
