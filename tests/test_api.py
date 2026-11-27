"""API integration tests with mocked external services (offline)."""

from unittest.mock import MagicMock, patch
import requests


def test_flask_startup_and_pages(client):
    """1. Flask startup serves dashboard HTML cleanly."""
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Nirikshan Navigator" in resp.data
    assert b"US AQI" in resp.data


def test_health_endpoint(client):
    """2. Health endpoint reports liveness, database_ok, and fallback_ready."""
    resp = client.get("/api/health")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["status"] == "ok"
    assert payload["data"]["database_ok"] is True
    assert payload["data"]["fallback_ready"] is True
    assert payload["meta"]["aqi_standard"] == "US_EPA"


def test_air_quality_endpoint_mocked(client, sample_open_meteo_aq, sample_open_meteo_weather):
    """3. AQI API service returns normalized Open-Meteo data with US EPA standard."""
    aq_mock = MagicMock()
    aq_mock.json.return_value = sample_open_meteo_aq
    aq_mock.raise_for_status.return_value = None

    w_mock = MagicMock()
    w_mock.json.return_value = sample_open_meteo_weather
    w_mock.raise_for_status.return_value = None

    with patch("backend.services.open_meteo_service.requests.get", side_effect=[aq_mock, w_mock]):
        resp = client.get("/api/air-quality?latitude=18.52&longitude=73.85&city=Pune")

    assert resp.status_code == 200
    data = resp.get_json()["data"]
    assert data["us_aqi"] == 92
    assert data["aqi_info"]["aqi_standard"] == "US_EPA"
    assert data["pollutants"]["pm2_5"] == 31.5
    assert data["dominant_pollutant"]["label"] == "PM2.5"


def test_invalid_coordinates_rejected(client):
    """4. Invalid coordinates return HTTP 400 INVALID_INPUT."""
    resp = client.get("/api/air-quality?latitude=190&longitude=73.85")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "INVALID_INPUT"

    resp2 = client.get("/api/air-quality?latitude=abc&longitude=73.85")
    assert resp2.status_code == 400


def test_invalid_city_search_rejected(client):
    """5. Empty or short city search returns HTTP 400 INVALID_INPUT."""
    resp = client.get("/api/geocode?city=a")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "INVALID_INPUT"


def test_missing_api_response_handled(client):
    """6. Empty/missing upstream Open-Meteo payload returns HTTP 502 UPSTREAM_ERROR."""
    empty_mock = MagicMock()
    empty_mock.json.return_value = {}
    empty_mock.raise_for_status.return_value = None

    with patch("backend.services.open_meteo_service.requests.get", return_value=empty_mock):
        resp = client.get("/api/air-quality?latitude=18.52&longitude=73.85")

    assert resp.status_code == 502
    assert resp.get_json()["error"]["code"] == "UPSTREAM_ERROR"


def test_api_timeout_handled(client):
    """7. Open-Meteo API timeout returns HTTP 502 UPSTREAM_ERROR gracefully."""
    with patch("backend.services.open_meteo_service.requests.get", side_effect=requests.Timeout("timed out")):
        resp = client.get("/api/air-quality?latitude=18.52&longitude=73.85")

    assert resp.status_code == 502
    assert resp.get_json()["error"]["code"] == "UPSTREAM_ERROR"


def test_invalid_requests_and_404(client):
    """18. Malformed JSON bodies and unknown API routes return structured errors."""
    resp = client.post("/api/exposure/analyze", data="not json", content_type="application/json")
    assert resp.status_code == 400

    resp404 = client.get("/api/nonexistent-endpoint")
    assert resp404.status_code == 404
    assert resp404.get_json()["error"]["code"] == "NOT_FOUND"
