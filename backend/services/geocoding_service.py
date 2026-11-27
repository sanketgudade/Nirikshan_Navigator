"""Open-Meteo Geocoding API integration."""

import logging
from typing import Dict, List
import requests
from backend.utils.cache import TTLCache
from backend.utils.validators import validate_city_query

logger = logging.getLogger(__name__)
_geocode_cache = TTLCache(default_ttl=600, max_items=128)


class GeocodingError(Exception):
    """Raised when geocoding fails due to upstream or network error."""


def search_city(
    city_query: str,
    base_url: str = "https://geocoding-api.open-meteo.com/v1/search",
    timeout: int = 10,
    count: int = 6,
) -> List[Dict]:
    """Search cities/locations using Open-Meteo Geocoding API."""
    clean_query, err = validate_city_query(city_query)
    if err:
        raise ValueError(err)

    cache_key = f"geo:{clean_query.lower()}:{count}"
    cached = _geocode_cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        resp = requests.get(
            base_url,
            params={"name": clean_query, "count": count, "language": "en", "format": "json"},
            timeout=timeout,
        )
        resp.raise_for_status()
        payload = resp.json()
    except requests.Timeout as exc:
        logger.warning("Geocoding API timeout for query")
        raise GeocodingError("Location search timed out. Please try again.") from exc
    except requests.RequestException as exc:
        logger.warning("Geocoding API request failed: %s", type(exc).__name__)
        raise GeocodingError("Unable to reach the geocoding service right now.") from exc
    except ValueError as exc:
        raise GeocodingError("Received invalid JSON from geocoding service.") from exc

    results = []
    for item in payload.get("results") or []:
        lat = item.get("latitude")
        lon = item.get("longitude")
        if lat is None or lon is None:
            continue
        results.append(
            {
                "id": item.get("id"),
                "name": item.get("name"),
                "latitude": round(float(lat), 4),
                "longitude": round(float(lon), 4),
                "country": item.get("country") or "",
                "admin1": item.get("admin1") or "",
                "timezone": item.get("timezone") or "auto",
                "display_name": ", ".join(
                    p for p in [item.get("name"), item.get("admin1"), item.get("country")] if p
                ),
            }
        )

    _geocode_cache.set(cache_key, results)
    return results
