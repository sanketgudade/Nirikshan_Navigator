"""Open-Meteo Air Quality and Weather API retrieval & normalization."""

import logging
from typing import Dict, Optional
import requests
from backend.utils.cache import TTLCache
from backend.utils.helpers import safe_round, utc_now_iso

logger = logging.getLogger(__name__)
_aq_cache = TTLCache(default_ttl=300, max_items=128)


class OpenMeteoError(Exception):
    """Raised when Open-Meteo API fails or returns unusable responses."""


def _pick_nearest_hour_index(times: list, current_time: Optional[str]) -> int:
    if not times:
        return 0
    if current_time and current_time in times:
        return times.index(current_time)
    if current_time:
        prefix = current_time[:13]
        for idx, t in enumerate(times):
            if str(t).startswith(prefix):
                return idx
    return 0


def fetch_environmental_data(
    latitude: float,
    longitude: float,
    aq_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality",
    weather_url: str = "https://api.open-meteo.com/v1/forecast",
    timeout: int = 10,
    use_cache: bool = True,
    cache_ttl: Optional[int] = None,
) -> Dict:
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
        "current": "us_aqi,pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone",
        "hourly": "us_aqi,pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone",
        "forecast_days": 4,
        "timezone": "auto",
    }
    weather_params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "forecast_days": 4,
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

    weather_json = {}
    weather_available = True
    try:
        w_resp = requests.get(weather_url, params=weather_params, timeout=timeout)
        w_resp.raise_for_status()
        weather_json = w_resp.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("Open-Meteo Weather API unavailable: %s", type(exc).__name__)
        weather_available = False

    aq_current = aq_json.get("current") or {}
    aq_hourly = aq_json.get("hourly") or {}
    w_current = weather_json.get("current") or {}
    w_hourly = weather_json.get("hourly") or {}

    if not aq_current and not aq_hourly.get("time"):
        raise OpenMeteoError("Open-Meteo returned no air quality data for these coordinates.")

    times = aq_hourly.get("time") or []
    idx = _pick_nearest_hour_index(times, aq_current.get("time"))

    def _current_or_hourly(key: str):
        val = aq_current.get(key)
        if val is None:
            arr = aq_hourly.get(key) or []
            if idx < len(arr):
                val = arr[idx]
        return val

    us_aqi_raw = _current_or_hourly("us_aqi")
    us_aqi = int(round(us_aqi_raw)) if us_aqi_raw is not None else None

    pollutants = {
        "pm2_5": safe_round(_current_or_hourly("pm2_5"), 1),
        "pm10": safe_round(_current_or_hourly("pm10"), 1),
        "ozone": safe_round(_current_or_hourly("ozone"), 1),
        "nitrogen_dioxide": safe_round(_current_or_hourly("nitrogen_dioxide"), 1),
        "sulphur_dioxide": safe_round(_current_or_hourly("sulphur_dioxide"), 1),
        "carbon_monoxide": safe_round(_current_or_hourly("carbon_monoxide"), 1),
    }

    weather = {
        "available": weather_available,
        "temperature_c": safe_round(w_current.get("temperature_2m"), 1),
        "humidity_pct": safe_round(w_current.get("relative_humidity_2m"), 0),
        "wind_speed_kmh": safe_round(w_current.get("wind_speed_10m"), 1),
        "weather_code": w_current.get("weather_code"),
    }

    hourly_series = []
    w_times = w_hourly.get("time") or []
    w_time_map = {t: i for i, t in enumerate(w_times)}

    for i, ts in enumerate(times):
        wi = w_time_map.get(ts)
        hourly_series.append(
            {
                "time": ts,
                "us_aqi": (
                    int(round(aq_hourly["us_aqi"][i]))
                    if aq_hourly.get("us_aqi") and i < len(aq_hourly["us_aqi"]) and aq_hourly["us_aqi"][i] is not None
                    else None
                ),
                "pm2_5": safe_round(
                    aq_hourly["pm2_5"][i] if aq_hourly.get("pm2_5") and i < len(aq_hourly["pm2_5"]) else None, 1
                ),
                "pm10": safe_round(
                    aq_hourly["pm10"][i] if aq_hourly.get("pm10") and i < len(aq_hourly["pm10"]) else None, 1
                ),
                "ozone": safe_round(
                    aq_hourly["ozone"][i] if aq_hourly.get("ozone") and i < len(aq_hourly["ozone"]) else None, 1
                ),
                "nitrogen_dioxide": safe_round(
                    aq_hourly["nitrogen_dioxide"][i]
                    if aq_hourly.get("nitrogen_dioxide") and i < len(aq_hourly["nitrogen_dioxide"])
                    else None,
                    1,
                ),
                "temperature_c": safe_round(
                    w_hourly["temperature_2m"][wi]
                    if wi is not None and w_hourly.get("temperature_2m") and wi < len(w_hourly["temperature_2m"])
                    else None,
                    1,
                ),
                "wind_speed_kmh": safe_round(
                    w_hourly["wind_speed_10m"][wi]
                    if wi is not None and w_hourly.get("wind_speed_10m") and wi < len(w_hourly["wind_speed_10m"])
                    else None,
                    1,
                ),
                "humidity_pct": safe_round(
                    w_hourly["relative_humidity_2m"][wi]
                    if wi is not None and w_hourly.get("relative_humidity_2m") and wi < len(w_hourly["relative_humidity_2m"])
                    else None,
                    0,
                ),
            }
        )

    result = {
        "coordinates": {
            "latitude": round(float(aq_json.get("latitude", latitude)), 4),
            "longitude": round(float(aq_json.get("longitude", longitude)), 4),
        },
        "timezone": aq_json.get("timezone") or "UTC",
        "observation_time": aq_current.get("time") or (times[idx] if times else utc_now_iso()),
        "fetched_at": utc_now_iso(),
        "us_aqi": us_aqi,
        "pollutants": pollutants,
        "weather": weather,
        "hourly": hourly_series,
        "provenance": {
            "air_quality": "Live model data (Open-Meteo)",
            "forecast": "Forecast (Open-Meteo)",
            "resolution_note": "Open-Meteo provides ~11 km atmospheric grid estimates, not ground station readings.",
        },
    }

    if use_cache:
        _aq_cache.set(cache_key, result, ttl=cache_ttl)
    return result
