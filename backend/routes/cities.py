"""Multi-City Comparison and Saved Favorite Cities endpoints."""

from flask import Blueprint, current_app, request
from backend.models.database import delete_saved_city, list_saved_cities, save_city
from backend.services.aqi_service import calculate_us_aqi_from_pm, classify_us_aqi, identify_dominant_pollutant
from backend.services.geocoding_service import GeocodingError, search_city
from backend.services.open_meteo_service import OpenMeteoError, fetch_environmental_data
from backend.utils.constants import AQI_STANDARD
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text, validate_coordinates

cities_bp = Blueprint("cities_api", __name__)


@cities_bp.post("/api/cities/compare")
def api_cities_compare():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    cities_input = body.get("cities")
    if not isinstance(cities_input, list) or len(cities_input) < 2 or len(cities_input) > 5:
        return api_error("INVALID_INPUT", "Provide between 2 and 5 cities to compare.", 400)

    compared = []
    for entry in cities_input:
        name = ""
        lat = lon = None
        if isinstance(entry, dict) and entry.get("latitude") is not None and entry.get("longitude") is not None:
            lat, lon, err = validate_coordinates(entry.get("latitude"), entry.get("longitude"))
            if err:
                compared.append({"name": sanitize_text(entry.get("name") or "Unknown", 80), "error": err})
                continue
            name = sanitize_text(entry.get("name") or f"{lat}, {lon}", 100)
        else:
            q = sanitize_text(entry if isinstance(entry, str) else (entry or {}).get("name"), 100)
            if not q:
                compared.append({"name": "Invalid", "error": "Empty city name"})
                continue
            try:
                hits = search_city(
                    q,
                    base_url=current_app.config["OPEN_METEO_GEOCODING_URL"],
                    timeout=current_app.config["OPEN_METEO_TIMEOUT"],
                    count=1,
                )
            except (ValueError, GeocodingError) as exc:
                compared.append({"name": q, "error": str(exc)})
                continue
            if not hits:
                compared.append({"name": q, "error": "City not found"})
                continue
            name = hits[0]["display_name"]
            lat = hits[0]["latitude"]
            lon = hits[0]["longitude"]

        try:
            env = fetch_environmental_data(
                lat,
                lon,
                aq_url=current_app.config["OPEN_METEO_AQ_URL"],
                weather_url=current_app.config["OPEN_METEO_WEATHER_URL"],
                timeout=current_app.config["OPEN_METEO_TIMEOUT"],
                use_cache=current_app.config["CACHE_TTL_SECONDS"] > 0,
            )
            us_aqi = env["us_aqi"]
            if us_aqi is None:
                us_aqi = calculate_us_aqi_from_pm(env["pollutants"].get("pm2_5"), env["pollutants"].get("pm10"))
            aqi_info = classify_us_aqi(us_aqi)
            dom = identify_dominant_pollutant(env["pollutants"])
            compared.append(
                {
                    "name": name,
                    "coordinates": env["coordinates"],
                    "aqi_standard": AQI_STANDARD,
                    "us_aqi": us_aqi,
                    "category": aqi_info["category"],
                    "color": aqi_info["color"],
                    "dominant_pollutant": dom.get("label"),
                    "pollutants": env["pollutants"],
                    "weather": env["weather"],
                    "fetched_at": env["fetched_at"],
                    "error": None,
                }
            )
        except OpenMeteoError as exc:
            compared.append({"name": name, "coordinates": {"latitude": lat, "longitude": lon}, "error": str(exc)})

    return api_success(
        {"aqi_standard": AQI_STANDARD, "cities": compared},
        source="open-meteo",
        provenance="Live model data (Open-Meteo)",
    )


@cities_bp.get("/api/cities/saved")
def api_list_saved_cities():
    cities = list_saved_cities(current_app.config["DATABASE_PATH"])
    return api_success({"cities": cities}, provenance="SQLite saved cities")


@cities_bp.post("/api/cities/saved")
def api_add_saved_city():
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
    deleted = delete_saved_city(current_app.config["DATABASE_PATH"], city_id)
    if not deleted:
        return api_error("NOT_FOUND", "Saved city not found.", 404)
    return api_success({"deleted_id": city_id}, provenance="SQLite saved cities")
