"""EcoImpact sustainability tracking & Eco-Challenges endpoints."""

from typing import Any, Dict, Tuple
from flask import Blueprint, current_app, request
from backend.models.database import (
    add_sustainability_activity,
    get_sustainability_activities,
    list_eco_challenges,
    toggle_eco_challenge,
)
from backend.services.sustainability_service import calculate_co2_savings, summarize_sustainability
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text, validate_positive_float

sustainability_bp = Blueprint("sustainability_api", __name__)
RECENT_ACTIVITY_LIMIT = 15


def _load_sustainability_state(db_path: str) -> Tuple[Dict[str, Any], list, list]:
    """Load persisted eco-activities, challenges, and computed summary."""
    activities = get_sustainability_activities(db_path)
    challenges = list_eco_challenges(db_path)
    summary = summarize_sustainability(activities, challenges)
    return summary, activities, challenges


@sustainability_bp.post("/api/sustainability/calculate")
def api_sustainability_calculate():
    """Calculate estimated CO2 avoided using UK DEFRA 2023 factors and optionally persist the trip."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    activity_type = sanitize_text(body.get("activity_type"), 30).lower()
    distance_km, dist_err = validate_positive_float(
        body.get("distance_km"), "distance_km", min_val=0.1, max_val=2000.0
    )
    if dist_err:
        return api_error("INVALID_INPUT", dist_err, 400)

    try:
        calc = calculate_co2_savings(activity_type, distance_km)
    except ValueError as exc:
        return api_error("INVALID_INPUT", str(exc), 400)

    db_path = current_app.config["DATABASE_PATH"]
    saved_entry = None
    if bool(body.get("save", True)):
        notes = sanitize_text(body.get("notes") or "", 200)
        saved_entry = add_sustainability_activity(
            db_path,
            activity_type=calc["activity_type"],
            distance_km=calc["distance_km"],
            co2_saved_g=calc["co2_saved_g"],
            notes=notes,
        )

    summary, activities, _ = _load_sustainability_state(db_path)
    return api_success(
        {
            "calculation": calc,
            "saved_entry": saved_entry,
            "summary": summary,
            "recent_activities": activities[:RECENT_ACTIVITY_LIMIT],
        },
        provenance="Computed by Nirikshan (rule-based) using UK DEFRA 2023 factors",
    )


@sustainability_bp.get("/api/sustainability/summary")
def api_sustainability_summary():
    """Return aggregated CO2 savings, weekly sustainability score, and eco-challenges."""
    summary, activities, challenges = _load_sustainability_state(current_app.config["DATABASE_PATH"])
    return api_success(
        {
            "summary": summary,
            "recent_activities": activities[:RECENT_ACTIVITY_LIMIT],
            "challenges": challenges,
        },
        provenance="Computed by Nirikshan (rule-based) from SQLite history",
    )


@sustainability_bp.get("/api/sustainability/challenges")
def api_list_challenges():
    """List all eco-challenges and completion statuses."""
    challenges = list_eco_challenges(current_app.config["DATABASE_PATH"])
    return api_success({"challenges": challenges}, provenance="SQLite eco-challenges")


@sustainability_bp.post("/api/sustainability/challenges/<code>/toggle")
def api_toggle_challenge(code: str):
    """Toggle completion status of an eco-challenge by code."""
    clean_code = sanitize_text(code, 60)
    updated = toggle_eco_challenge(current_app.config["DATABASE_PATH"], clean_code)
    if not updated:
        return api_error("NOT_FOUND", "Eco-challenge not found.", 404)
    return api_success({"challenge": updated}, provenance="SQLite eco-challenges")
