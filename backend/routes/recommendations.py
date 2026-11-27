"""Health Intelligence and Recommendation endpoints."""

from flask import Blueprint, current_app, request
from backend.models.database import get_preferences
from backend.routes import extract_coordinates, fetch_resolved_environmental_context
from backend.services.forecast_service import analyze_forecast
from backend.services.open_meteo_service import OpenMeteoError
from backend.services.recommendation_service import build_daily_air_action_plan, generate_health_intelligence
from backend.utils.constants import HEALTH_CATEGORIES
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text

recommendations_bp = Blueprint("recommendations_api", __name__)


def _handle_health_or_recommendations():
    """Shared handler for personalized health guidance, daily plan, and activity windows."""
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
        resolved = fetch_resolved_environmental_context(lat, lon)
    except OpenMeteoError as exc:
        return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo")

    env = resolved["env"]
    us_aqi = resolved["us_aqi"]
    dominant = resolved["dominant"]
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
