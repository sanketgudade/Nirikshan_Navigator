"""Shared route helpers and Flask blueprint registration."""

from typing import Dict, Optional, Tuple
from flask import current_app, request
from backend.models.database import get_preferences
from backend.services.aqi_service import (
    calculate_us_aqi_from_pm,
    classify_us_aqi,
    identify_dominant_pollutant,
)
from backend.services.open_meteo_service import fetch_environmental_data
from backend.utils.validators import sanitize_text, validate_coordinates


def extract_coordinates(allow_default: bool = False) -> Tuple[Optional[float], Optional[float], str, Optional[str]]:
    """
    Extract and validate latitude/longitude from query args or JSON body.
    Supports both `latitude`/`longitude` and `lat`/`lon` parameter names.
    """
    data = request.get_json(silent=True) or {}
    lat_raw = request.args.get("latitude") or request.args.get("lat") or data.get("latitude") or data.get("lat")
    lon_raw = request.args.get("longitude") or request.args.get("lon") or data.get("longitude") or data.get("lon")
    city = sanitize_text(request.args.get("city") or data.get("city") or "", max_length=100)

    if (lat_raw is None or lon_raw is None) and allow_default:
        prefs = get_preferences(current_app.config["DATABASE_PATH"])
        lat_raw = prefs.get("default_lat", 18.5204)
        lon_raw = prefs.get("default_lon", 73.8567)
        if not city:
            city = prefs.get("default_city", "Pune")

    lat, lon, err = validate_coordinates(lat_raw, lon_raw)
    if err:
        return None, None, city, err
    if not city:
        city = f"{lat}, {lon}"
    return lat, lon, city, None


def fetch_resolved_environmental_context(lat: float, lon: float) -> Dict:
    """
    Retrieve normalized Open-Meteo data and enrich it with US EPA AQI fallback,
    AQI classification, and dominant pollutant analysis in one shared call path.
    """
    cache_ttl = current_app.config.get("CACHE_TTL_SECONDS", 300)
    env = fetch_environmental_data(
        lat,
        lon,
        aq_url=current_app.config["OPEN_METEO_AQ_URL"],
        weather_url=current_app.config["OPEN_METEO_WEATHER_URL"],
        timeout=current_app.config["OPEN_METEO_TIMEOUT"],
        use_cache=cache_ttl > 0,
        cache_ttl=cache_ttl,
    )
    us_aqi = env["us_aqi"]
    aqi_calculated = False
    if us_aqi is None:
        us_aqi = calculate_us_aqi_from_pm(
            env["pollutants"].get("pm2_5"), env["pollutants"].get("pm10")
        )
        aqi_calculated = us_aqi is not None

    return {
        "env": env,
        "us_aqi": us_aqi,
        "aqi_calculated": aqi_calculated,
        "aqi_info": classify_us_aqi(us_aqi),
        "dominant": identify_dominant_pollutant(env["pollutants"]),
    }


def register_blueprints(app) -> None:
    """Register all page and REST API blueprints."""
    from backend.routes.air_quality import air_quality_bp
    from backend.routes.alerts import alerts_bp
    from backend.routes.analytics import analytics_bp
    from backend.routes.assistant import assistant_bp
    from backend.routes.cities import cities_bp
    from backend.routes.commute import commute_bp
    from backend.routes.dashboard import dashboard_bp
    from backend.routes.exposure import exposure_bp
    from backend.routes.forecast import forecast_bp
    from backend.routes.geocoding import geocoding_bp
    from backend.routes.health import health_bp
    from backend.routes.indoor import indoor_bp
    from backend.routes.pages import pages_bp
    from backend.routes.recommendations import recommendations_bp
    from backend.routes.sustainability import sustainability_bp

    for bp in (
        pages_bp,
        health_bp,
        geocoding_bp,
        air_quality_bp,
        dashboard_bp,
        forecast_bp,
        assistant_bp,
        recommendations_bp,
        exposure_bp,
        commute_bp,
        indoor_bp,
        sustainability_bp,
        analytics_bp,
        cities_bp,
        alerts_bp,
    ):
        app.register_blueprint(bp)
