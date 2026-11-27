"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration for Nirikshan Navigator."""

    APP_NAME = "Nirikshan Navigator"
    APP_VERSION = "1.0.0"

    FLASK_ENV = os.environ.get("FLASK_ENV", "development")
    DEBUG = FLASK_ENV == "development"
    TESTING = False

    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32).hex()

    # SQLite database path (migration-friendly SQL design)
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", str(BASE_DIR / "database" / "nirikshan.db")
    )

    # External APIs
    OPEN_METEO_AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
    OPEN_METEO_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
    OPEN_METEO_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    OPEN_METEO_TIMEOUT = int(os.environ.get("OPEN_METEO_TIMEOUT", "10"))

    # Gemini AI (google-genai SDK)
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    GEMINI_TIMEOUT = int(os.environ.get("GEMINI_TIMEOUT", "10"))
    GEMINI_DAILY_CAP = int(os.environ.get("GEMINI_DAILY_CAP", "200"))

    # Caching, Rate Limiting & CORS
    CACHE_TTL_SECONDS = int(os.environ.get("CACHE_TTL_SECONDS", "300"))
    AI_RATE_LIMIT_PER_MIN = int(os.environ.get("AI_RATE_LIMIT_PER_MIN", "15"))
    _default_cors = "*" if FLASK_ENV == "development" else ""
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", _default_cors)

    # Security cookie & payload limits
    MAX_CONTENT_LENGTH = 1024 * 1024  # 1 MB request body limit
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = FLASK_ENV == "production"


class TestingConfig(Config):
    """Configuration used during automated pytest runs."""

    TESTING = True
    DEBUG = False
    GEMINI_API_KEY = ""
    CACHE_TTL_SECONDS = 0
