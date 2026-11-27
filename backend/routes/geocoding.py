"""Geocoding search route via Open-Meteo Geocoding API."""

from flask import Blueprint, current_app, request
from backend.services.geocoding_service import GeocodingError, search_city
from backend.utils.helpers import api_error, api_success

geocoding_bp = Blueprint("geocoding_api", __name__)


@geocoding_bp.get("/api/geocode")
def api_geocode():
    """Search matching cities via Open-Meteo geocoding for the user's query string."""
    city = request.args.get("city", "")
    try:
        results = search_city(
            city,
            base_url=current_app.config["OPEN_METEO_GEOCODING_URL"],
            timeout=current_app.config["OPEN_METEO_TIMEOUT"],
        )
    except ValueError as exc:
        return api_error("INVALID_INPUT", str(exc), 400)
    except GeocodingError as exc:
        return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo-geocoding")

    return api_success(
        {"query": city.strip(), "results": results},
        source="open-meteo-geocoding",
        provenance="Geocoding (Open-Meteo)",
    )
