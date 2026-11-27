"""Tests for Health Intelligence, Indoor Air Guardian, and CleanRoute."""

from backend.services.commute_service import compare_commute_modes
from backend.services.indoor_service import analyze_indoor_environment
from backend.services.recommendation_service import build_daily_air_action_plan, generate_health_intelligence


def test_recommendation_engine_levels():
    """13. Recommendation engine maps US EPA AQI bands to LOW / MODERATE / HIGH."""
    dom = {"label": "PM2.5", "precautions": "Avoid dusty corridors."}

    low = generate_health_intelligence(35, dom, category="general_adult")
    assert low["risk_level"] == "LOW"

    mod = generate_health_intelligence(120, dom, category="respiratory_sensitive")
    assert mod["risk_level"] == "MODERATE"
    assert "medical" in mod["disclaimer"].lower()

    high = generate_health_intelligence(175, dom, category="child")
    assert high["risk_level"] == "HIGH"


def test_daily_action_plan_generation():
    """Daily Air Action Plan produces morning, afternoon, and evening guidance."""
    plan = build_daily_air_action_plan("Pune", 80, {"label": "PM2.5"}, forecast_analysis=None)
    assert len(plan["slots"]) == 3
    assert plan["city"] == "Pune"


def test_indoor_air_guardian_advisory():
    """Indoor Air Guardian generates tailored advice and non-measurement disclaimer."""
    res = analyze_indoor_environment(
        outdoor_us_aqi=160,
        outdoor_pm2_5=65.0,
        ventilation="poor",
        cooking_frequency="high",
        smoking_exposure="occasional",
    )
    assert res["advisory_level"] == "HIGH ATTENTION"
    assert "does not measure actual indoor air quality" in res["disclaimer"].lower()


def test_cleanroute_commute_comparison():
    """CleanRoute uses Haversine straight-line distance and includes city-scale banner."""
    res = compare_commute_modes(
        origin_name="Pune",
        origin_lat=18.5204,
        origin_lon=73.8567,
        dest_name="Pimpri-Chinchwad",
        dest_lat=18.6298,
        dest_lon=73.7997,
        pm2_5=28.0,
        us_aqi=85,
    )
    assert res["straight_line_distance_km"] > 10.0
    assert "11 km grid" in res["banner"]
    assert len(res["options"]) == 6
