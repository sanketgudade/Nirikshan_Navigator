"""Health Intelligence and Recommendation endpoints."""

from flask import Blueprint, current_app, request
from backend.models.database import get_preferences
from backend.routes import extract_coordinates
from backend.services.aqi_service import calculate_us_aqi_from_pm, identify_dominant_pollutant
from backend.services.forecast_service import analyze_forecast
from backend.services.open_meteo_service import OpenMeteoError, fetch_environmental_data
from backend.services.recommendation_service import build_daily_air_action_plan, generate_health_intelligence
from backend.utils.constants import HEALTH_CATEGORIES
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text

recommendations_bp = Blueprint("recommendations_api", __name__)


def _handle_health_or_recommendations():
    body = request.get_json(silent=True) or {}
    lat, lon, city, err = extract_coordinates(allow_default=True)
    if err:
        return api_error("INVALID_INPUT", err, 400)

    prefs = get_preferences(current_app.config["DATABASE_PATH"])
    category = sanitize_text(body.get("health_category") or body.get("category") or prefs.get("health_category") or "general_adult", 50)
    if category not in HEALTH_CATEGORIES:
        return api_error("INVALID_INPUT", f"Invalid health category. Choose from: {', '.join(HEALTH_CATEGORIES.keys())}.", 400)

    activity = sanitize_text(body.get("activity") or "walking", 40)

    try:
        env = fetch_environmental_data(
            lat,
            lon,
            aq_url=current_app.config["OPEN_METEO_AQ_URL"],
            weather_url=current_app.config["OPEN_METEO_WEATHER_URL"],
            timeout=current_app.config["OPEN_METEO_TIMEOUT"],
            use_cache=current_app.config["CACHE_TTL_SECONDS"] > 0,
        )
    except OpenMeteoError as exc:
        return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo")

    us_aqi = env["us_aqi"]
    if us_aqi is None:
        us_aqi = calculate_us_aqi_from_pm(env["pollutants"].get("pm2_5"), env["pollutants"].get("pm10"))
    dominant = identify_dominant_pollutant(env["pollutants"])
    forecast_analysis = analyze_forecast(env["hourly"], activity=activity)

    health = generate_health_intelligence(us_aqi, dominant, category=category, forecast_analysis=forecast_analysis)
    daily_plan = build_daily_air_action_plan(city, us_aqi, dominant, forecast_analysis, category=category)

    return api_success(
        {
            "city": city,
            "coordinates": env["coordinates"],
            "health": health,
            "daily_action_plan": daily_plan,
            "activity_planner": forecast_analysis["activity_planner"],
            "dominant_pollutant": dominant,
        },
        source="open-meteo",
        provenance="Computed by Nirikshan (rule-based) from Live model data (Open-Meteo)",
    )


@recommendations_bp.post("/api/recommendations")
def api_recommendations():
    return _handle_health_or_recommendations()


@recommendations_bp.post("/api/health/analyze")
def api_health_analyze():
    return _handle_health_or_recommendations()
