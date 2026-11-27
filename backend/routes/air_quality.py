"""Raw normalized Open-Meteo Air Quality & Weather route."""

from flask import Blueprint
from backend.routes import extract_coordinates, fetch_resolved_environmental_context
from backend.services.open_meteo_service import OpenMeteoError
from backend.utils.helpers import api_error, api_success

air_quality_bp = Blueprint("air_quality_api", __name__)


@air_quality_bp.get("/api/air-quality")
def api_air_quality():
    """Return normalized Open-Meteo current air quality, dominant pollutant, and weather."""
    lat, lon, city, err = extract_coordinates(allow_default=False)
    if err:
        return api_error("INVALID_INPUT", err, 400)

    try:
        resolved = fetch_resolved_environmental_context(lat, lon)
    except OpenMeteoError as exc:
        return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo")

    env = resolved["env"]
    return api_success(
        {
            "city": city,
            "coordinates": env["coordinates"],
            "timezone": env["timezone"],
            "observation_time": env["observation_time"],
            "fetched_at": env["fetched_at"],
            "us_aqi": resolved["us_aqi"],
            "aqi_calculated_fallback": resolved["aqi_calculated"],
            "aqi_info": resolved["aqi_info"],
            "pollutants": env["pollutants"],
            "dominant_pollutant": resolved["dominant"],
            "weather": env["weather"],
            "provenance": env["provenance"],
        },
        source="open-meteo",
        provenance="Live model data (Open-Meteo)",
    )
