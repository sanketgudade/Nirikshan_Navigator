"""Tests for SQLite database operations and Alerts REST endpoints."""

from backend.models.database import (
    add_sustainability_activity,
    get_preferences,
    list_eco_challenges,
    save_city,
    save_snapshot,
    get_snapshots,
    toggle_eco_challenge,
    update_preferences,
)


def test_database_crud_operations(app):
    """16. SQLite initialization, preferences, saved cities, snapshots, and eco-challenges."""
    db_path = app.config["DATABASE_PATH"]

    prefs = get_preferences(db_path)
    assert prefs["default_city"] == "Pune"

    updated = update_preferences(db_path, {"theme": "light", "health_category": "child"})
    assert updated["theme"] == "light"
    assert updated["health_category"] == "child"

    city = save_city(db_path, "Mumbai", 19.076, 72.8777, "India", "Maharashtra")
    assert city["name"] == "Mumbai"

    save_snapshot(db_path, {"city": "Pune", "latitude": 18.52, "longitude": 73.85, "us_aqi": 84, "pm2_5": 27.5})
    snaps = get_snapshots(db_path, 18.52, 73.85, days=7)
    assert len(snaps) == 1
    assert snaps[0]["us_aqi"] == 84

    challenges = list_eco_challenges(db_path)
    assert len(challenges) == 5
    toggled = toggle_eco_challenge(db_path, challenges[0]["code"])
    assert toggled["completed"] == 1

    act = add_sustainability_activity(db_path, "metro", 12.0, 1812.0, "College trip")
    assert act["co2_saved_g"] == 1812.0


def test_alert_crud_endpoints(client):
    """17. Alerts REST endpoints create, list, validate, and delete alert rules."""
    create_resp = client.post("/api/alerts", json={"city": "Pune", "metric": "us_aqi", "threshold": 120})
    assert create_resp.status_code == 201
    alert_id = create_resp.get_json()["data"]["alert"]["id"]

    list_resp = client.get("/api/alerts")
    assert list_resp.status_code == 200
    assert len(list_resp.get_json()["data"]["alerts"]) == 1

    del_resp = client.delete(f"/api/alerts/{alert_id}")
    assert del_resp.status_code == 200

    bad_resp = client.post("/api/alerts", json={"city": "Pune", "metric": "invalid_metric", "threshold": 100})
    assert bad_resp.status_code == 400
