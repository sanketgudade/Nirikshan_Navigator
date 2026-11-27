"""Unit tests for US EPA AQI calculation, pollutant interpretation, and spike detector."""

from backend.services.aqi_service import (
    calculate_us_aqi_from_pm,
    classify_us_aqi,
    compute_city_environmental_score,
    format_pollutant_cards,
    identify_dominant_pollutant,
)
from backend.services.forecast_service import detect_pollution_spikes


def test_us_aqi_calculation_and_classification():
    """8. US EPA AQI calculation from PM2.5 and classification bands."""
    assert calculate_us_aqi_from_pm(9.0, None) == 50
    assert calculate_us_aqi_from_pm(35.4, None) == 100
    assert classify_us_aqi(42)["category"] == "Good"
    assert classify_us_aqi(88)["category"] == "Moderate"
    assert classify_us_aqi(135)["category"] == "Unhealthy for Sensitive Groups"
    assert classify_us_aqi(180)["category"] == "Unhealthy"
    assert classify_us_aqi(None)["category"] == "Unavailable"


def test_pollutant_interpretation_preserves_nulls():
    """9. Pollutant interpretation identifies dominant pollutant and never converts null to 0."""
    pollutants = {
        "pm2_5": 42.0,
        "pm10": 75.0,
        "ozone": None,
        "nitrogen_dioxide": 20.0,
        "sulphur_dioxide": None,
        "carbon_monoxide": 310.0,
    }
    dom = identify_dominant_pollutant(pollutants)
    assert dom["label"] == "PM2.5"
    assert dom["value"] == 42.0

    cards = {c["key"]: c for c in format_pollutant_cards(pollutants)}
    assert cards["ozone"]["value"] is None
    assert cards["ozone"]["display_value"] == "Not available"


def test_city_environmental_score_handles_missing_data():
    """Composite score re-normalizes weights when some pollutants are unavailable."""
    score_obj = compute_city_environmental_score(60, {"pm2_5": 18.0, "pm10": None, "nitrogen_dioxide": None, "ozone": None})
    assert 0 <= score_obj["score"] <= 100
    assert "Not an official government rating" in score_obj["disclaimer"]


def test_pollution_spike_detector():
    """Statistical spike detector identifies >=25 US AQI step jumps."""
    series = [
        {"time": "2026-11-27T08:00", "us_aqi": 55},
        {"time": "2026-11-27T09:00", "us_aqi": 90},
        {"time": "2026-11-27T10:00", "us_aqi": 92},
    ]
    res = detect_pollution_spikes(series)
    assert res["spikes_detected"] >= 1
    assert "not a verified ground pollution incident" in res["disclaimer"].lower()
