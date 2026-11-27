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


def test_security_headers_and_nan_validation(client):
    """19. Security headers (CSP, nosniff, frame) are attached and NaN/Inf inputs are rejected."""
    resp = client.get("/api/health")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert "Content-Security-Policy" in resp.headers
    assert "Permissions-Policy" in resp.headers

    nan_coord = client.get("/api/air-quality?latitude=nan&longitude=73.85")
    assert nan_coord.status_code == 400

    nan_exp = client.post("/api/exposure/analyze", json={"duration_hours": "nan", "pm2_5": 25.0})
    assert nan_exp.status_code == 400


def test_dashboard_and_forecast_integration(client, sample_open_meteo_aq, sample_open_meteo_weather):
    """20. Dashboard & forecast endpoints integrate Open-Meteo data, City Score, and daily plan."""
    aq_mock = MagicMock()
    aq_mock.json.return_value = sample_open_meteo_aq
    aq_mock.raise_for_status.return_value = None

    w_mock = MagicMock()
    w_mock.json.return_value = sample_open_meteo_weather
    w_mock.raise_for_status.return_value = None

    with patch("backend.services.open_meteo_service.requests.get", side_effect=[aq_mock, w_mock, aq_mock, w_mock]):
        dash_resp = client.get("/api/dashboard?latitude=18.52&longitude=73.85&city=Pune")
        fc_resp = client.get("/api/forecast?latitude=18.52&longitude=73.85&activity=running")

    assert dash_resp.status_code == 200
    dash = dash_resp.get_json()["data"]
    assert dash["city"] == "Pune"
    assert dash["city_environmental_score"]["score"] is not None
    assert len(dash["daily_action_plan"]["slots"]) == 3

    assert fc_resp.status_code == 200
    fc = fc_resp.get_json()["data"]
    assert len(fc["hourly_24h"]) > 0
    assert fc["activity_planner"]["activity"] == "running"


def test_commute_indoor_sustainability_and_cities_routes(client, sample_open_meteo_aq, sample_open_meteo_weather):
    """21. Commute, Indoor, Sustainability, and City Comparison routes return valid envelopes."""
    geo_pune = MagicMock()
    geo_pune.json.return_value = {"results": [{"id": 1, "name": "Pune", "latitude": 18.52, "longitude": 73.85, "country": "India", "admin1": "Maharashtra"}]}
    geo_pune.raise_for_status.return_value = None

    geo_mum = MagicMock()
    geo_mum.json.return_value = {"results": [{"id": 2, "name": "Mumbai", "latitude": 19.07, "longitude": 72.87, "country": "India", "admin1": "Maharashtra"}]}
    geo_mum.raise_for_status.return_value = None

    geo_nashik = MagicMock()
    geo_nashik.json.return_value = {"results": [{"id": 3, "name": "Nashik", "latitude": 19.99, "longitude": 73.78, "country": "India", "admin1": "Maharashtra"}]}
    geo_nashik.raise_for_status.return_value = None

    geo_nagpur = MagicMock()
    geo_nagpur.json.return_value = {"results": [{"id": 4, "name": "Nagpur", "latitude": 21.14, "longitude": 79.08, "country": "India", "admin1": "Maharashtra"}]}
    geo_nagpur.raise_for_status.return_value = None

    aq_mock = MagicMock()
    aq_mock.json.return_value = sample_open_meteo_aq
    aq_mock.raise_for_status.return_value = None

    w_mock = MagicMock()
    w_mock.json.return_value = sample_open_meteo_weather
    w_mock.raise_for_status.return_value = None

    geo_responses = iter([geo_pune, geo_mum, geo_nashik, geo_nagpur])
    om_responses = iter([aq_mock, w_mock, aq_mock, w_mock, aq_mock, w_mock])

    def _route_requests_get(url, **kwargs):
        if "geocoding-api" in url:
            return next(geo_responses)
        return next(om_responses)

    with patch("requests.get", side_effect=_route_requests_get):
        c_resp = client.post("/api/commute/compare", json={"origin": "Pune", "destination": "Mumbai"})
        cities_resp = client.post("/api/cities/compare", json={"cities": ["Nashik", "Nagpur"]})

    assert c_resp.status_code == 200
    assert c_resp.get_json()["data"]["recommended"]["mode"] in ("metro", "bus", "cycle", "walk", "carpool", "car")
    assert cities_resp.status_code == 200
    assert len(cities_resp.get_json()["data"]["cities"]) == 2

    indoor_resp = client.post("/api/indoor/analyze", json={"outdoor_us_aqi": 115, "ventilation": "poor"})
    assert indoor_resp.status_code == 200
    assert indoor_resp.get_json()["data"]["advisory_level"] in ("GOOD PRACTICES", "MODERATE ATTENTION", "HIGH ATTENTION")

    eco_resp = client.post("/api/sustainability/calculate", json={"activity_type": "metro", "distance_km": 10})
    assert eco_resp.status_code == 200
    assert eco_resp.get_json()["data"]["calculation"]["co2_saved_g"] == 1510.0


def test_assistant_rate_limit_429(app, client, sample_open_meteo_aq, sample_open_meteo_weather):
    """22. AI assistant enforces per-minute rate limit and returns HTTP 429 RATE_LIMITED."""
    app.config["AI_RATE_LIMIT_PER_MIN"] = 2
    aq_mock = MagicMock()
    aq_mock.json.return_value = sample_open_meteo_aq
    aq_mock.raise_for_status.return_value = None
    w_mock = MagicMock()
    w_mock.json.return_value = sample_open_meteo_weather
    w_mock.raise_for_status.return_value = None

    with patch("backend.services.open_meteo_service.requests.get", side_effect=[aq_mock, w_mock, aq_mock, w_mock]):
        r1 = client.post("/api/assistant/chat", json={"message": "Safe to jog?", "latitude": 18.52, "longitude": 73.85})
        r2 = client.post("/api/assistant/chat", json={"message": "Dominant pollutant?", "latitude": 18.52, "longitude": 73.85})
    r3 = client.post("/api/assistant/chat", json={"message": "Indoor tips?", "latitude": 18.52, "longitude": 73.85})

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    assert r3.get_json()["error"]["code"] == "RATE_LIMITED"


def test_payload_too_large_413(client):
    """23. Oversized request payloads (>1 MB) return structured HTTP 413 PAYLOAD_TOO_LARGE."""
    oversized = '{"message": "' + ("a" * (1024 * 1024 + 64)) + '"}'
    resp = client.post("/api/assistant/chat", data=oversized, content_type="application/json")
    assert resp.status_code == 413
    assert resp.get_json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_dashboard_triggers_active_alert(client, sample_open_meteo_aq, sample_open_meteo_weather):
    """24. Dashboard evaluates configured alerts and reports triggered thresholds."""
    alert_resp = client.post("/api/alerts", json={"city": "Pune", "metric": "us_aqi", "threshold": 80})
    assert alert_resp.status_code == 201

    aq_mock = MagicMock()
    aq_mock.json.return_value = sample_open_meteo_aq
    aq_mock.raise_for_status.return_value = None
    w_mock = MagicMock()
    w_mock.json.return_value = sample_open_meteo_weather
    w_mock.raise_for_status.return_value = None

    with patch("backend.services.open_meteo_service.requests.get", side_effect=[aq_mock, w_mock]):
        dash_resp = client.get("/api/dashboard?latitude=18.52&longitude=73.85&city=Pune")

    assert dash_resp.status_code == 200
    triggered = dash_resp.get_json()["data"]["triggered_alerts"]
    assert len(triggered) == 1
    assert triggered[0]["metric"] == "us_aqi"
    assert triggered[0]["current_value"] == 92
