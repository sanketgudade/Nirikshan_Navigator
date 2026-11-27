"""Raw normalized Open-Meteo Air Quality & Weather route."""

from flask import Blueprint, current_app
from backend.routes import extract_coordinates
from backend.services.aqi_service import calculate_us_aqi_from_pm, classify_us_aqi, identify_dominant_pollutant
from backend.services.open_meteo_service import OpenMeteoError, fetch_environmental_data
from backend.utils.helpers import api_error, api_success

air_quality_bp = Blueprint("air_quality_api", __name__)


@air_quality_bp.get("/api/air-quality")
def api_air_quality():
    lat, lon, city, err = extract_coordinates(allow_default=False)
    if err:
        return api_error("INVALID_INPUT", err, 400)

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
    aqi_calculated = False
    if us_aqi is None:
        us_aqi = calculate_us_aqi_from_pm(env["pollutants"].get("pm2_5"), env["pollutants"].get("pm10"))
        aqi_calculated = us_aqi is not None

    aqi_info = classify_us_aqi(us_aqi)
    dominant = identify_dominant_pollutant(env["pollutants"])

    return api_success(
        {
            "city": city,
            "coordinates": env["coordinates"],
            "timezone": env["timezone"],
            "observation_time": env["observation_time"],
            "fetched_at": env["fetched_at"],
            "us_aqi": us_aqi,
            "aqi_calculated_fallback": aqi_calculated,
            "aqi_info": aqi_info,
            "pollutants": env["pollutants"],
            "dominant_pollutant": dominant,
            "weather": env["weather"],
            "provenance": env["provenance"],
        },
        source="open-meteo",
        provenance="Live model data (Open-Meteo)",
    )
