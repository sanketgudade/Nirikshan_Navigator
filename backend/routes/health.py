"""Health check and guest user preferences endpoints."""

from flask import Blueprint, current_app, request
from backend.models.database import check_db_health, get_preferences, update_preferences
from backend.utils.constants import HEALTH_CATEGORIES
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text, validate_coordinates

health_bp = Blueprint("health_api", __name__)


@health_bp.get("/api/health")
def api_health():
    """Liveness and readiness check."""
    db_ok = check_db_health(current_app.config["DATABASE_PATH"])
    return api_success(
        {
            "status": "ok" if db_ok else "degraded",
            "app": current_app.config["APP_NAME"],
            "version": current_app.config["APP_VERSION"],
            "environment": current_app.config["FLASK_ENV"],
            "database_ok": db_ok,
            "gemini_configured": bool(current_app.config.get("GEMINI_API_KEY")),
            "fallback_ready": True,
        },
        source="nirikshan-health",
        provenance="System status",
    )


@health_bp.get("/api/preferences")
def api_get_preferences():
    """Return persisted guest theme, health profile, and default location preferences."""
    prefs = get_preferences(current_app.config["DATABASE_PATH"])
    return api_success(prefs, provenance="SQLite guest preferences")


@health_bp.post("/api/preferences")
def api_update_preferences():
    """Validate and update guest theme, health profile, or default location preferences."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON request body is required.", 400)

    updates = {}
    if "theme" in body:
        theme = sanitize_text(body.get("theme"), 16).lower()
        if theme not in ("dark", "light"):
            return api_error("INVALID_INPUT", "Theme must be 'dark' or 'light'.", 400)
        updates["theme"] = theme

    if "health_category" in body:
        cat = sanitize_text(body.get("health_category"), 50)
        if cat not in HEALTH_CATEGORIES:
            return api_error("INVALID_INPUT", "Unsupported health category.", 400)
        updates["health_category"] = cat

    if "default_city" in body:
        city = sanitize_text(body.get("default_city"), 100)
        if city:
            updates["default_city"] = city

    if "default_lat" in body or "default_lon" in body:
        lat, lon, err = validate_coordinates(body.get("default_lat"), body.get("default_lon"))
        if err:
            return api_error("INVALID_INPUT", err, 400)
        updates["default_lat"] = lat
        updates["default_lon"] = lon

    updated = update_preferences(current_app.config["DATABASE_PATH"], updates)
    return api_success(updated, provenance="SQLite guest preferences")
