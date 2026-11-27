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


def test_cleanroute_missing_pm25_disclosure():
    """CleanRoute explicitly discloses when midpoint PM2.5 exposure data is unavailable."""
    res = compare_commute_modes(
        origin_name="Pune",
        origin_lat=18.5204,
        origin_lon=73.8567,
        dest_name="Pimpri-Chinchwad",
        dest_lat=18.6298,
        dest_lon=73.7997,
        pm2_5=None,
        us_aqi=None,
    )
    assert "unavailable" in res["why_recommended"].lower()
    assert any("pm2.5" in lim.lower() for lim in res["limitations"])


def test_indian_household_and_commuter_profiles_and_plants():
    """Household/commuter profiles and indoor plants/household habits guidance work cleanly."""
    dom = {"label": "PM2.5", "precautions": "Limit roadside exertion."}
    fam = generate_health_intelligence(165, dom, category="family_kids_seniors")
    com = generate_health_intelligence(95, dom, category="daily_office_commuter")
    assert fam["risk_level"] == "HIGH"
    assert "children" in fam["personalized_guidance"].lower()
    assert com["risk_level"] == "MODERATE"
    assert "combine errands" in com["personalized_guidance"].lower()

    indoor = analyze_indoor_environment(outdoor_us_aqi=170, outdoor_pm2_5=72.0)
    assert "household_habits_and_plants" in indoor["recommendations"]
    assert "hepa" in indoor["recommendations"]["household_habits_and_plants"].lower()
