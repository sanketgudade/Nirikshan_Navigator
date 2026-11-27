"""Personal Exposure Intelligence endpoint."""

from flask import Blueprint, request
from backend.routes import extract_coordinates, fetch_resolved_environmental_context
from backend.services.exposure_service import calculate_exposure
from backend.services.open_meteo_service import OpenMeteoError
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text, validate_positive_float

exposure_bp = Blueprint("exposure_api", __name__)


@exposure_bp.post("/api/exposure/analyze")
def api_exposure_analyze():
    """Calculate relative PM2.5 exposure indicator (ug/m3 * hours) from live or input PM2.5."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    duration, dur_err = validate_positive_float(body.get("duration_hours"), "duration_hours", min_val=0.1, max_val=24.0)
    if dur_err:
        return api_error("INVALID_INPUT", dur_err, 400)

    activity_type = sanitize_text(body.get("activity_type") or "walking", 40)
    pm2_5_input = body.get("pm2_5")
    city = sanitize_text(body.get("city") or "", 100)

    if pm2_5_input is not None and str(pm2_5_input).strip() != "":
        pm2_5, pm_err = validate_positive_float(pm2_5_input, "pm2_5", min_val=0.0, max_val=1500.0)
        if pm_err:
            return api_error("INVALID_INPUT", pm_err, 400)
        loc_name = city or "User-specified PM2.5"
    else:
        lat, lon, resolved_city, coord_err = extract_coordinates(allow_default=True)
        if coord_err:
            return api_error("INVALID_INPUT", coord_err, 400)
        loc_name = city or resolved_city
        try:
            resolved = fetch_resolved_environmental_context(lat, lon)
        except OpenMeteoError as exc:
            return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo")
        pm2_5 = resolved["env"]["pollutants"].get("pm2_5")

    try:
        result = calculate_exposure(pm2_5=pm2_5, duration_hours=duration, activity_type=activity_type, location_name=loc_name)
    except ValueError as exc:
        return api_error("MISSING_PM25", str(exc), 400)

    return api_success(
        result,
        provenance="Computed by Nirikshan (rule-based) using Live model data (Open-Meteo)",
    )
