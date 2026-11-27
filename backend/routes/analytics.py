"""Analytics history & statistical Spike Detector endpoint."""

from flask import Blueprint, current_app, request
from backend.models.database import get_snapshots
from backend.routes import extract_coordinates
from backend.services.forecast_service import detect_pollution_spikes
from backend.utils.helpers import api_error, api_success

analytics_bp = Blueprint("analytics_api", __name__)


@analytics_bp.get("/api/analytics/history")
def api_analytics_history():
    """Return stored SQLite air-quality snapshots and statistical spike analysis."""
    lat, lon, city, err = extract_coordinates(allow_default=True)
    if err:
        return api_error("INVALID_INPUT", err, 400)

    days_raw = request.args.get("days", "7")
    try:
        days = max(1, min(90, int(days_raw)))
    except ValueError:
        return api_error("INVALID_INPUT", "days must be an integer between 1 and 90.", 400)

    snapshots = get_snapshots(current_app.config["DATABASE_PATH"], lat, lon, days=days)
    spikes = detect_pollution_spikes(snapshots)

    return api_success(
        {
            "city": city,
            "coordinates": {"latitude": lat, "longitude": lon},
            "days": days,
            "snapshot_count": len(snapshots),
            "snapshots": snapshots,
            "spike_detector": spikes,
            "note": (
                "Historical snapshots reflect readings actually fetched and stored by this "
                "Nirikshan Navigator instance over time."
            ),
        },
        provenance="SQLite stored snapshots (Open-Meteo origin)",
    )
