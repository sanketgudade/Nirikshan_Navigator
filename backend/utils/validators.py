"""Input validation and sanitization helpers."""

import math
import re
from typing import Optional, Tuple

CITY_RE = re.compile(r"^[A-Za-z0-9\s,.\-'()]{1,100}$")


def validate_coordinates(lat_raw, lon_raw) -> Tuple[Optional[float], Optional[float], Optional[str]]:
    """Validate latitude (-90..90) and longitude (-180..180), rejecting NaN/Inf."""
    if lat_raw is None or lon_raw is None or str(lat_raw).strip() == "" or str(lon_raw).strip() == "":
        return None, None, "Both latitude and longitude are required."
    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except (TypeError, ValueError):
        return None, None, "Latitude and longitude must be valid numbers."
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None, None, "Latitude and longitude must be finite numbers."
    if not (-90.0 <= lat <= 90.0):
        return None, None, "Latitude must be between -90 and 90."
    if not (-180.0 <= lon <= 180.0):
        return None, None, "Longitude must be between -180 and 180."
    return round(lat, 6), round(lon, 6), None


def sanitize_text(value: Optional[str], max_length: int = 500) -> str:
    """Strip control characters and trim length for safe handling."""
    if value is None:
        return ""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(value)).strip()
    return cleaned[:max_length]


def validate_city_query(city_raw: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Validate and sanitize a city search string."""
    city = sanitize_text(city_raw, max_length=100)
    if not city or len(city) < 2:
        return None, "Please enter at least 2 characters for the city name."
    if not CITY_RE.match(city):
        return None, "City name contains unsupported characters."
    return city, None


def validate_positive_float(
    val_raw, field_name: str, min_val: float = 0.01, max_val: float = 10000.0
) -> Tuple[Optional[float], Optional[str]]:
    """Validate a bounded positive floating-point number."""
    if val_raw is None or str(val_raw).strip() == "":
        return None, f"{field_name} is required."
    try:
        val = float(val_raw)
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid number."
    if not math.isfinite(val) or val < min_val or val > max_val:
        return None, f"{field_name} must be between {min_val} and {max_val}."
    return round(val, 4), None
