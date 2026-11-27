"""Forecast & Outdoor Activity Planner endpoint."""

from flask import Blueprint, request
from backend.routes import extract_coordinates, fetch_resolved_environmental_context
from backend.services.forecast_service import analyze_forecast
from backend.services.open_meteo_service import OpenMeteoError
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text

forecast_bp = Blueprint("forecast_api", __name__)


@forecast_bp.get("/api/forecast")
def api_forecast():
    """Return 24-hour and multi-day forecast trends, activity windows, and spike analysis."""
    lat, lon, city, err = extract_coordinates(allow_default=True)
    if err:
        return api_error("INVALID_INPUT", err, 400)

    activity = sanitize_text(request.args.get("activity") or "walking", 40)

    try:
        resolved = fetch_resolved_environmental_context(lat, lon)
    except OpenMeteoError as exc:
        return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo")

    env = resolved["env"]

    analysis = analyze_forecast(env["hourly"], activity=activity)
    analysis["city"] = city
    analysis["coordinates"] = env["coordinates"]
    analysis["fetched_at"] = env["fetched_at"]

    return api_success(
        analysis,
        source="open-meteo",
        provenance="Forecast (Open-Meteo)",
    )
