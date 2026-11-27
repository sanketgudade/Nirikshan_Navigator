"""Forecast & Outdoor Activity Planner endpoint."""

from flask import Blueprint, current_app, request
from backend.routes import extract_coordinates
from backend.services.forecast_service import analyze_forecast
from backend.services.open_meteo_service import OpenMeteoError, fetch_environmental_data
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text

forecast_bp = Blueprint("forecast_api", __name__)


@forecast_bp.get("/api/forecast")
def api_forecast():
    lat, lon, city, err = extract_coordinates(allow_default=True)
    if err:
        return api_error("INVALID_INPUT", err, 400)

    activity = sanitize_text(request.args.get("activity") or "walking", 40)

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

    analysis = analyze_forecast(env["hourly"], activity=activity)
    analysis["city"] = city
    analysis["coordinates"] = env["coordinates"]
    analysis["fetched_at"] = env["fetched_at"]

    return api_success(
        analysis,
        source="open-meteo",
        provenance="Forecast (Open-Meteo)",
    )
