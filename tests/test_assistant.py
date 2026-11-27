"""Tests for Nirikshan AI Assistant: Gemini integration, fallback, and malformed output handling."""

import json
from unittest.mock import MagicMock, patch
from backend.services.gemini_service import ask_nirikshan_ai


SAMPLE_CONTEXT = {
    "city": "Pune",
    "coordinates": {"latitude": 18.52, "longitude": 73.85},
    "us_aqi": 88,
    "aqi_category": "Moderate",
    "pollutants": {"pm2_5": 29.0, "pm10": 60.0},
    "dominant_pollutant": {"label": "PM2.5", "value": 29.0, "unit": "µg/m³", "explanation": "PM2.5 is elevated."},
    "weather": {"temperature_c": 27.0, "wind_speed_kmh": 10.0},
}


def test_gemini_integration_valid_json(tmp_path):
    """10. Gemini integration validates structured JSON output from google-genai SDK."""
    valid_payload = {
        "direct_answer": "Moderate conditions in Pune (US AQI 88); jogging is acceptable for most adults.",
        "summary": "Current US AQI is 88 (Moderate) with PM2.5 at 29.0 µg/m³.",
        "risk_level": "moderate",
        "dominant_pollutant": "PM2.5",
        "pollutant_explanation": "Fine particulate matter is the main contributor.",
        "recommendations": ["Prefer parks away from busy roads.", "Monitor comfort if sensitive."],
        "suggested_action": "Choose an early morning window if possible.",
        "best_activity_window": "06:00",
        "reasoning": "Based on Open-Meteo US AQI 88 and PM2.5 29.0 µg/m³.",
        "data_used": ["US AQI: 88", "PM2.5: 29.0 µg/m³"],
        "confidence": "moderate",
        "confidence_reason": "Grid-level ~11 km estimate.",
        "limitations": ["Not medical advice."],
    }

    fake_resp = MagicMock()
    fake_resp.text = json.dumps(valid_payload)
    fake_client = MagicMock()
    fake_client.models.generate_content.return_value = fake_resp

    with patch("google.genai.Client", return_value=fake_client):
        res = ask_nirikshan_ai(
            "Is it safe to jog in Pune?",
            SAMPLE_CONTEXT,
            api_key="dummy-test-key",
            db_path=str(tmp_path / "ai.db"),
        )

    assert res["used_fallback"] is False
    assert res["risk_level"] == "moderate"
    assert "US EPA AQI" in " ".join(res["limitations"])


def test_assistant_fallback_without_key():
    """11. Deterministic fallback operates cleanly when Gemini key is absent."""
    res = ask_nirikshan_ai(
        "Is it safe to jog in Pune today?",
        SAMPLE_CONTEXT,
        api_key="",
    )
    assert res["used_fallback"] is True
    assert "Pune" in res["direct_answer"]
    assert res["confidence"] in ("high", "moderate", "low")


def test_malformed_ai_response_triggers_fallback():
    """12. Malformed Gemini JSON falls back safely without crashing."""
    bad_resp = MagicMock()
    bad_resp.text = "{not-valid-json"
    fake_client = MagicMock()
    fake_client.models.generate_content.return_value = bad_resp

    with patch("google.genai.Client", return_value=fake_client):
        res = ask_nirikshan_ai(
            "Which pollutant is dominating?",
            SAMPLE_CONTEXT,
            api_key="dummy-test-key",
        )

    assert res["used_fallback"] is True
    assert res["dominant_pollutant"] == "PM2.5"
