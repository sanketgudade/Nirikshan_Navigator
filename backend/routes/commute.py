"""CleanRoute AI commute comparison endpoint."""

from flask import Blueprint, current_app, request
from backend.services.aqi_service import calculate_us_aqi_from_pm
from backend.services.commute_service import compare_commute_modes
from backend.services.geocoding_service import GeocodingError, search_city
from backend.services.open_meteo_service import OpenMeteoError, fetch_environmental_data
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text, validate_coordinates

commute_bp = Blueprint("commute_api", __name__)


def _resolve_endpoint(raw_obj, fallback_label: str):
    """Resolve either explicit coordinates or geocode a city/place query."""
    if isinstance(raw_obj, dict) and raw_obj.get("latitude") is not None and raw_obj.get("longitude") is not None:
        lat, lon, err = validate_coordinates(raw_obj.get("latitude"), raw_obj.get("longitude"))
        if err:
            raise ValueError(err)
        name = sanitize_text(raw_obj.get("name") or fallback_label, 100)
        return name, lat, lon

    query = sanitize_text(raw_obj if isinstance(raw_obj, str) else (raw_obj or {}).get("name"), 100)
    if not query:
        raise ValueError(f"{fallback_label} location is required.")
    matches = search_city(
        query,
        base_url=current_app.config["OPEN_METEO_GEOCODING_URL"],
        timeout=current_app.config["OPEN_METEO_TIMEOUT"],
        count=1,
    )
    if not matches:
        raise ValueError(f"Could not find coordinates for '{query}'.")
    top = matches[0]
    return top["display_name"], top["latitude"], top["longitude"]


@commute_bp.post("/api/commute/compare")
def api_commute_compare():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    preferred = sanitize_text(body.get("preferred_mode") or "public_transport", 30)

    try:
        o_name, o_lat, o_lon = _resolve_endpoint(body.get("origin"), "Origin")
        d_name, d_lat, d_lon = _resolve_endpoint(body.get("destination"), "Destination")
    except ValueError as exc:
        return api_error("INVALID_INPUT", str(exc), 400)
    except GeocodingError as exc:
        return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo-geocoding")

    mid_lat = round((o_lat + d_lat) / 2.0, 4)
    mid_lon = round((o_lon + d_lon) / 2.0, 4)

    us_aqi = None
    pm2_5 = None
    try:
        env = fetch_environmental_data(
            mid_lat,
            mid_lon,
            aq_url=current_app.config["OPEN_METEO_AQ_URL"],
            weather_url=current_app.config["OPEN_METEO_WEATHER_URL"],
            timeout=current_app.config["OPEN_METEO_TIMEOUT"],
            use_cache=current_app.config["CACHE_TTL_SECONDS"] > 0,
        )
        pm2_5 = env["pollutants"].get("pm2_5")
        us_aqi = env["us_aqi"]
        if us_aqi is None:
            us_aqi = calculate_us_aqi_from_pm(pm2_5, env["pollutants"].get("pm10"))
    except OpenMeteoError as exc:
        return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo")

    result = compare_commute_modes(
        origin_name=o_name,
        origin_lat=o_lat,
        origin_lon=o_lon,
        dest_name=d_name,
        dest_lat=d_lat,
        dest_lon=d_lon,
        pm2_5=pm2_5,
        us_aqi=us_aqi,
        preferred_mode=preferred,
    )

    return api_success(
        result,
        source="open-meteo",
        provenance="Computed by Nirikshan (rule-based) using Live model data (Open-Meteo)",
    )
