"""Frontend HTML page routes served by Flask."""

from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def index():
    return render_template("dashboard.html", active_page="dashboard", page_title="Overview")


@pages_bp.get("/dashboard")
def dashboard():
    return render_template("dashboard.html", active_page="dashboard", page_title="Overview")


@pages_bp.get("/assistant")
def assistant():
    return render_template("assistant.html", active_page="assistant", page_title="AI Air Assistant")


@pages_bp.get("/map")
def air_map():
    return render_template("air-map.html", active_page="map", page_title="Pollution Map")


@pages_bp.get("/health")
def health():
    return render_template("health.html", active_page="health", page_title="Health & Exposure Intelligence")


@pages_bp.get("/commute")
def commute():
    return render_template("commute.html", active_page="commute", page_title="CleanRoute AI")


@pages_bp.get("/indoor")
def indoor():
    return render_template("indoor.html", active_page="indoor", page_title="Indoor Air Guardian")


@pages_bp.get("/analytics")
def analytics():
    return render_template("analytics.html", active_page="analytics", page_title="Pollution Analytics")


@pages_bp.get("/sustainability")
def sustainability():
    return render_template("sustainability.html", active_page="sustainability", page_title="EcoImpact Tracker")


@pages_bp.get("/cities")
def cities():
    return render_template("cities.html", active_page="cities", page_title="City Comparison")


@pages_bp.get("/alerts")
def alerts():
    return render_template("alerts.html", active_page="alerts", page_title="Smart Alerts")


@pages_bp.get("/settings")
def settings():
    return render_template("settings.html", active_page="settings", page_title="Settings")
