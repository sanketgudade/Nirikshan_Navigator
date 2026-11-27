"""Multi-City Comparison and Saved Favorite Cities endpoints."""

from typing import Any, Dict

from flask import Blueprint, current_app, request
from backend.models.database import delete_saved_city, list_saved_cities, save_city
from backend.routes import fetch_resolved_environmental_context
from backend.services.geocoding_service import GeocodingError, search_city
from backend.services.open_meteo_service import OpenMeteoError
from backend.utils.constants import AQI_STANDARD
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text, validate_coordinates

cities_bp = Blueprint("cities_api", __name__)


def _resolve_and_fetch_city(entry: Any) -> Dict[str, Any]:
    """Resolve coordinates for a city comparison entry and return its AQI snapshot."""
    if isinstance(entry, dict) and entry.get("latitude") is not None and entry.get("longitude") is not None:
        lat, lon, err = validate_coordinates(entry.get("latitude"), entry.get("longitude"))
        if err:
            return {"name": sanitize_text(entry.get("name") or "Unknown", 80), "error": err}
        name = sanitize_text(entry.get("name") or f"{lat}, {lon}", 100)
    else:
        query = sanitize_text(entry if isinstance(entry, str) else (entry or {}).get("name"), 100)
        if not query:
            return {"name": "Invalid", "error": "Empty city name"}
        try:
            hits = search_city(
                query,
                base_url=current_app.config["OPEN_METEO_GEOCODING_URL"],
                timeout=current_app.config["OPEN_METEO_TIMEOUT"],
                count=1,
            )
        except (ValueError, GeocodingError) as exc:
            return {"name": query, "error": str(exc)}
        if not hits:
            return {"name": query, "error": "City not found"}
        name = hits[0]["display_name"]
        lat = hits[0]["latitude"]
        lon = hits[0]["longitude"]

    try:
        resolved = fetch_resolved_environmental_context(lat, lon)
        env = resolved["env"]
        aqi_info = resolved["aqi_info"]
        dom = resolved["dominant"]
        return {
            "name": name,
            "coordinates": env["coordinates"],
            "aqi_standard": AQI_STANDARD,
            "us_aqi": resolved["us_aqi"],
            "category": aqi_info["category"],
            "color": aqi_info["color"],
            "dominant_pollutant": dom.get("label"),
            "pollutants": env["pollutants"],
            "weather": env["weather"],
            "fetched_at": env["fetched_at"],
            "error": None,
        }
    except OpenMeteoError as exc:
        return {"name": name, "coordinates": {"latitude": lat, "longitude": lon}, "error": str(exc)}


@cities_bp.post("/api/cities/compare")
def api_cities_compare():
    """Compare 2 to 5 cities side by side under the unified US EPA AQI standard."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    cities_input = body.get("cities")
    if not isinstance(cities_input, list) or len(cities_input) < 2 or len(cities_input) > 5:
        return api_error("INVALID_INPUT", "Provide between 2 and 5 cities to compare.", 400)

    compared = [_resolve_and_fetch_city(entry) for entry in cities_input]

    return api_success(
        {"aqi_standard": AQI_STANDARD, "cities": compared},
        source="open-meteo",
        provenance="Live model data (Open-Meteo)",
    )


@cities_bp.get("/api/cities/saved")
def api_list_saved_cities():
    """Return all guest favorite cities stored in SQLite."""
    cities = list_saved_cities(current_app.config["DATABASE_PATH"])
    return api_success({"cities": cities}, provenance="SQLite saved cities")


@cities_bp.post("/api/cities/saved")
def api_add_saved_city():
    """Validate and save a favorite city to SQLite."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    name = sanitize_text(body.get("name"), 100)
    if not name:
        return api_error("INVALID_INPUT", "City name is required.", 400)
    lat, lon, err = validate_coordinates(body.get("latitude"), body.get("longitude"))
    if err:
        return api_error("INVALID_INPUT", err, 400)

    saved = save_city(
        current_app.config["DATABASE_PATH"],
        name=name,
        lat=lat,
        lon=lon,
        country=sanitize_text(body.get("country") or "", 80),
        admin1=sanitize_text(body.get("admin1") or "", 80),
    )
    return api_success({"city": saved}, status_code=201, provenance="SQLite saved cities")


@cities_bp.delete("/api/cities/saved/<int:city_id>")
def api_remove_saved_city(city_id: int):
    """Remove a saved city by ID."""
    deleted = delete_saved_city(current_app.config["DATABASE_PATH"], city_id)
    if not deleted:
        return api_error("NOT_FOUND", "Saved city not found.", 404)
    return api_success({"deleted_id": city_id}, provenance="SQLite saved cities")
