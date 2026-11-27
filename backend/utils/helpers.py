"""Shared helper functions: JSON envelopes, timestamps, Haversine distance."""

import math
from datetime import datetime, timezone
from flask import jsonify
from backend.utils.constants import AQI_STANDARD


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def api_success(
    data,
    source: str = "nirikshan",
    provenance: str = "Computed by Nirikshan (rule-based)",
    status_code: int = 200,
    extra_meta: dict = None,
):
    """Build standardized success JSON response."""
    meta = {
        "source": source,
        "provenance": provenance,
        "timestamp": utc_now_iso(),
        "aqi_standard": AQI_STANDARD,
    }
    if extra_meta:
        meta.update(extra_meta)
    return jsonify({"ok": True, "data": data, "error": None, "meta": meta}), status_code


def api_error(
    code: str,
    message: str,
    status_code: int = 400,
    source: str = "nirikshan",
    data=None,
):
    """Build standardized error JSON response."""
    return (
        jsonify(
            {
                "ok": False,
                "data": data,
                "error": {"code": code, "message": message},
                "meta": {
                    "source": source,
                    "provenance": "Error response",
                    "timestamp": utc_now_iso(),
                    "aqi_standard": AQI_STANDARD,
                },
            }
        ),
        status_code,
    )


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle straight-line distance in kilometers between two coordinates."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(r * c, 2)


def safe_round(value, digits: int = 1):
    """Round numeric value if not None, otherwise preserve None."""
    if value is None:
        return None
    try:
        return round(float(value), digits)
    except (TypeError, ValueError):
        return None
