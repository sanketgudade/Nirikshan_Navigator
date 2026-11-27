"""Shared pytest fixtures for offline testing of Nirikshan Navigator."""

from pathlib import Path
import sys

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import pytest
from app import create_app
from backend.routes.assistant import _ai_rate_limiter
from backend.services.geocoding_service import _geocode_cache
from backend.services.open_meteo_service import _aq_cache
from config import TestingConfig


@pytest.fixture(autouse=True)
def clear_service_caches():
    """Ensure in-memory TTL caches and rate limiters are reset before each test."""
    _geocode_cache.clear()
    _aq_cache.clear()
    _ai_rate_limiter.reset()
    yield
    _geocode_cache.clear()
    _aq_cache.clear()
    _ai_rate_limiter.reset()


@pytest.fixture()
def app(tmp_path):
    """Create isolated Flask app instance backed by a temporary SQLite database."""
    class LocalTestConfig(TestingConfig):
        DATABASE_PATH = str(tmp_path / "test_nirikshan.db")

    flask_app = create_app(LocalTestConfig)
    yield flask_app


@pytest.fixture()
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture()
def sample_open_meteo_aq():
    """Realistic Open-Meteo Air Quality API response payload (mocked)."""
    return {
        "latitude": 18.5,
        "longitude": 73.875,
        "timezone": "Asia/Kolkata",
        "current": {
            "time": "2026-11-27T14:00",
            "us_aqi": 92,
            "pm2_5": 31.5,
            "pm10": 68.0,
            "carbon_monoxide": 420.0,
            "nitrogen_dioxide": 24.5,
            "sulphur_dioxide": 9.2,
            "ozone": 64.0,
        },
        "hourly": {
            "time": [
                "2026-11-27T06:00",
                "2026-11-27T09:00",
                "2026-11-27T14:00",
                "2026-11-27T18:00",
                "2026-11-27T21:00",
                "2026-11-27T23:00",
            ],
            "us_aqi": [62, 74, 92, 128, 105, 80],
            "pm2_5": [18.0, 23.0, 31.5, 46.0, 37.0, 26.0],
            "pm10": [40.0, 50.0, 68.0, 92.0, 75.0, 54.0],
            "carbon_monoxide": [300.0, 350.0, 420.0, 510.0, 460.0, 380.0],
            "nitrogen_dioxide": [18.0, 22.0, 24.5, 38.0, 31.0, 20.0],
            "sulphur_dioxide": [6.0, 7.0, 9.2, 11.0, 8.5, 7.0],
            "ozone": [35.0, 48.0, 64.0, 55.0, 40.0, 30.0],
        },
    }


@pytest.fixture()
def sample_open_meteo_weather():
    """Realistic Open-Meteo Weather API response payload (mocked)."""
    return {
        "latitude": 18.5,
        "longitude": 73.875,
        "current": {
            "time": "2026-11-27T14:00",
            "temperature_2m": 28.4,
            "relative_humidity_2m": 46,
            "wind_speed_10m": 11.2,
            "weather_code": 1,
        },
        "hourly": {
            "time": [
                "2026-11-27T06:00",
                "2026-11-27T09:00",
                "2026-11-27T14:00",
                "2026-11-27T18:00",
                "2026-11-27T21:00",
                "2026-11-27T23:00",
            ],
            "temperature_2m": [20.1, 24.5, 28.4, 25.0, 22.4, 21.0],
            "relative_humidity_2m": [68, 55, 46, 52, 60, 64],
            "wind_speed_10m": [5.5, 8.2, 11.2, 6.0, 4.8, 5.2],
        },
    }
