"""Open-Meteo Air Quality and Weather API retrieval & normalization."""

import logging
from typing import Any, Dict, List, Optional
import requests
from backend.utils.cache import TTLCache
from backend.utils.helpers import safe_round, utc_now_iso

logger = logging.getLogger(__name__)
_aq_cache = TTLCache(default_ttl=300, max_items=128)

AQ_FIELDS = "us_aqi,pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone"
WEATHER_CURRENT_FIELDS = "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code"
WEATHER_HOURLY_FIELDS = "temperature_2m,relative_humidity_2m,wind_speed_10m"
FORECAST_DAYS = 4


class OpenMeteoError(Exception):
    """Raised when Open-Meteo API fails or returns unusable responses."""


def _pick_nearest_hour_index(times: List[str], current_time: Optional[str]) -> int:
    """Find index in hourly timestamps matching current_time, defaulting to 0."""
    if not times or not current_time:
        return 0
    if current_time in times:
        return times.index(current_time)
    prefix = current_time[:13]
    for idx, ts in enumerate(times):
        if str(ts).startswith(prefix):
            return idx
    return 0


def _series_value(series: Dict[str, Any], key: str, index: Optional[int], digits: int = 1) -> Optional[float]:
    """Safely extract and round a numeric hourly series entry without substituting zeros."""
    if index is None:
        return None
    arr = series.get(key)
    if not arr or index >= len(arr):
        return None
    return safe_round(arr[index], digits)


def _fetch_weather_safe(weather_url: str, latitude: float, longitude: float, timeout: int) -> tuple[Dict[str, Any], bool]:
    """Fetch Open-Meteo weather context; degrade gracefully if weather API is unavailable."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": WEATHER_CURRENT_FIELDS,
        "hourly": WEATHER_HOURLY_FIELDS,
        "forecast_days": FORECAST_DAYS,
        "timezone": "auto",
    }
    try:
        resp = requests.get(weather_url, params=params, timeout=timeout)
        resp.raise_for_status()
        return resp.json(), True
    except (requests.RequestException, ValueError) as exc:
        logger.warning("Open-Meteo Weather API unavailable: %s", type(exc).__name__)
        return {}, False


def _extract_current_pollutants(aq_current: Dict[str, Any], aq_hourly: Dict[str, Any], idx: int) -> Dict[str, Optional[float]]:
    """Extract current pollutant readings with hourly-slot fallback, preserving None."""
    def _pick(key: str) -> Any:
        val = aq_current.get(key)
        if val is None:
            arr = aq_hourly.get(key) or []
            if idx < len(arr):
                val = arr[idx]
        return val

    return {
        "pm2_5": safe_round(_pick("pm2_5"), 1),
        "pm10": safe_round(_pick("pm10"), 1),
        "ozone": safe_round(_pick("ozone"), 1),
        "nitrogen_dioxide": safe_round(_pick("nitrogen_dioxide"), 1),
        "sulphur_dioxide": safe_round(_pick("sulphur_dioxide"), 1),
        "carbon_monoxide": safe_round(_pick("carbon_monoxide"), 1),
    }


def _extract_current_weather(w_current: Dict[str, Any], weather_available: bool) -> Dict[str, Any]:
    """Normalize current weather indicators."""
    return {
        "available": weather_available,
        "temperature_c": safe_round(w_current.get("temperature_2m"), 1),
        "humidity_pct": safe_round(w_current.get("relative_humidity_2m"), 0),
        "wind_speed_kmh": safe_round(w_current.get("wind_speed_10m"), 1),
        "weather_code": w_current.get("weather_code"),
    }


def _build_hourly_series(aq_hourly: Dict[str, Any], w_hourly: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Align hourly air quality and weather series by ISO timestamp."""
    times = aq_hourly.get("time") or []
    w_time_map = {t: i for i, t in enumerate(w_hourly.get("time") or [])}
    hourly_series: List[Dict[str, Any]] = []

    for i, ts in enumerate(times):
        wi = w_time_map.get(ts)
        raw_aqi = _series_value(aq_hourly, "us_aqi", i, digits=0)
        hourly_series.append(
            {
                "time": ts,
                "us_aqi": int(raw_aqi) if raw_aqi is not None else None,
                "pm2_5": _series_value(aq_hourly, "pm2_5", i, 1),
                "pm10": _series_value(aq_hourly, "pm10", i, 1),
                "ozone": _series_value(aq_hourly, "ozone", i, 1),
                "nitrogen_dioxide": _series_value(aq_hourly, "nitrogen_dioxide", i, 1),
                "temperature_c": _series_value(w_hourly, "temperature_2m", wi, 1),
                "wind_speed_kmh": _series_value(w_hourly, "wind_speed_10m", wi, 1),
                "humidity_pct": _series_value(w_hourly, "relative_humidity_2m", wi, 0),
            }
        )
    return hourly_series


def fetch_environmental_data(
    latitude: float,
    longitude: float,
    aq_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality",
    weather_url: str = "https://api.open-meteo.com/v1/forecast",
    timeout: int = 10,
    use_cache: bool = True,
    cache_ttl: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Fetch current and hourly forecast air quality + weather from Open-Meteo.
    Never fabricates values: missing fields remain None.
    """
    cache_key = f"om:{round(latitude, 3)}:{round(longitude, 3)}"
    if use_cache:
        cached = _aq_cache.get(cache_key)
        if cached is not None:
            return cached

    aq_params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": AQ_FIELDS,
        "hourly": AQ_FIELDS,
        "forecast_days": FORECAST_DAYS,
        "timezone": "auto",
    }
    try:
        aq_resp = requests.get(aq_url, params=aq_params, timeout=timeout)
        aq_resp.raise_for_status()
        aq_json = aq_resp.json()
    except requests.Timeout as exc:
        logger.warning("Open-Meteo Air Quality API timeout")
        raise OpenMeteoError("Air quality data request timed out.") from exc
    except requests.RequestException as exc:
        logger.warning("Open-Meteo Air Quality request error: %s", type(exc).__name__)
        raise OpenMeteoError("Unable to fetch air quality data from Open-Meteo.") from exc
    except ValueError as exc:
        raise OpenMeteoError("Invalid response format from Open-Meteo Air Quality API.") from exc

    aq_current = aq_json.get("current") or {}
    aq_hourly = aq_json.get("hourly") or {}
    if not aq_current and not aq_hourly.get("time"):
        raise OpenMeteoError("Open-Meteo returned no air quality data for these coordinates.")

    weather_json, weather_available = _fetch_weather_safe(weather_url, latitude, longitude, timeout)
    times = aq_hourly.get("time") or []
    idx = _pick_nearest_hour_index(times, aq_current.get("time"))

    us_aqi_raw = aq_current.get("us_aqi")
    if us_aqi_raw is None and idx < len(aq_hourly.get("us_aqi") or []):
        us_aqi_raw = aq_hourly["us_aqi"][idx]
    us_aqi = int(round(us_aqi_raw)) if us_aqi_raw is not None else None

    result: Dict[str, Any] = {
        "coordinates": {
            "latitude": round(float(aq_json.get("latitude", latitude)), 4),
            "longitude": round(float(aq_json.get("longitude", longitude)), 4),
        },
        "timezone": aq_json.get("timezone") or "UTC",
        "observation_time": aq_current.get("time") or (times[idx] if times else utc_now_iso()),
        "fetched_at": utc_now_iso(),
        "us_aqi": us_aqi,
        "pollutants": _extract_current_pollutants(aq_current, aq_hourly, idx),
        "weather": _extract_current_weather(weather_json.get("current") or {}, weather_available),
        "hourly": _build_hourly_series(aq_hourly, weather_json.get("hourly") or {}),
        "provenance": {
            "air_quality": "Live model data (Open-Meteo)",
            "forecast": "Forecast (Open-Meteo)",
            "resolution_note": "Open-Meteo provides ~11 km atmospheric grid estimates, not ground station readings.",
        },
    }

    if use_cache:
        _aq_cache.set(cache_key, result, ttl=cache_ttl)
    return result
