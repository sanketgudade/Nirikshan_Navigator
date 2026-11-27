"""Smart Alerts configuration and on-demand evaluation endpoints."""

from flask import Blueprint, current_app, request
from backend.models.database import create_alert, delete_alert, list_alerts
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text, validate_coordinates, validate_positive_float

alerts_bp = Blueprint("alerts_api", __name__)
VALID_METRICS = {"us_aqi", "pm2_5", "pm10"}


@alerts_bp.get("/api/alerts")
def api_get_alerts():
    """List configured air-quality threshold alerts."""
    alerts = list_alerts(current_app.config["DATABASE_PATH"])
    return api_success(
        {
            "alerts": alerts,
            "monitoring_note": (
                "Alerts are evaluated on demand when environmental data is fetched in the app; "
                "no continuous background daemon is running."
            ),
        },
        provenance="SQLite alerts",
    )


@alerts_bp.post("/api/alerts")
def api_create_alert():
    """Validate and persist a new air-quality threshold alert."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    city = sanitize_text(body.get("city"), 100)
    if not city:
        return api_error("INVALID_INPUT", "City name is required.", 400)

    metric = sanitize_text(body.get("metric"), 20).lower()
    if metric not in VALID_METRICS:
        return api_error("INVALID_INPUT", "metric must be one of: us_aqi, pm2_5, pm10.", 400)

    threshold, err = validate_positive_float(body.get("threshold"), "threshold", min_val=1.0, max_val=1000.0)
    if err:
        return api_error("INVALID_INPUT", err, 400)

    lat = lon = None
    if body.get("latitude") is not None and body.get("longitude") is not None:
        lat, lon, coord_err = validate_coordinates(body.get("latitude"), body.get("longitude"))
        if coord_err:
            return api_error("INVALID_INPUT", coord_err, 400)

    alert = create_alert(
        current_app.config["DATABASE_PATH"],
        city=city,
        metric=metric,
        threshold=threshold,
        latitude=lat,
        longitude=lon,
    )
    return api_success({"alert": alert}, status_code=201, provenance="SQLite alerts")


@alerts_bp.delete("/api/alerts/<int:alert_id>")
def api_delete_alert(alert_id: int):
    """Delete an alert rule by ID."""
    deleted = delete_alert(current_app.config["DATABASE_PATH"], alert_id)
    if not deleted:
        return api_error("NOT_FOUND", "Alert not found.", 404)
    return api_success({"deleted_id": alert_id}, provenance="SQLite alerts")
