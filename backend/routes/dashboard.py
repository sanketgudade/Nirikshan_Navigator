"""Bundled Intelligence Dashboard endpoint."""

from flask import Blueprint, current_app, request
from backend.models.database import get_preferences, list_alerts, mark_alert_triggered, save_snapshot
from backend.routes import extract_coordinates
from backend.services.aqi_service import (
    calculate_us_aqi_from_pm,
    classify_us_aqi,
    compute_city_environmental_score,
    format_pollutant_cards,
    identify_dominant_pollutant,
)
from backend.services.forecast_service import analyze_forecast
from backend.services.gemini_service import ask_nirikshan_ai
from backend.services.open_meteo_service import OpenMeteoError, fetch_environmental_data
from backend.services.recommendation_service import build_daily_air_action_plan, generate_health_intelligence
from backend.utils.constants import AQI_STANDARD, POLLUTANT_METADATA
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text

dashboard_bp = Blueprint("dashboard_api", __name__)


@dashboard_bp.get("/api/dashboard")
def api_dashboard():
    lat, lon, city, err = extract_coordinates(allow_default=True)
    if err:
        return api_error("INVALID_INPUT", err, 400)

    prefs = get_preferences(current_app.config["DATABASE_PATH"])
    category = sanitize_text(request.args.get("category") or prefs.get("health_category") or "general_adult", 50)
    include_ai = request.args.get("ai", "0") == "1"

    try:
        env = fetch_environmental_data(
            lat,
            lon,
            aq_url=current_app.config["OPEN_METEO_AQ_URL"],
            weather_url=current_app.config["OPEN_METEO_WEATHER_URL"],
            timeout=current_app.config["OPEN_METEO_TIMEOUT"],
            use_cache=current_app.config["CACHE_TTL_SECONDS"] > 0,
        )
    except OpenMeteoError as exc:
        return api_error("UPSTREAM_ERROR", str(exc), 502, source="open-meteo")

    us_aqi = env["us_aqi"]
    aqi_calculated = False
    if us_aqi is None:
        us_aqi = calculate_us_aqi_from_pm(env["pollutants"].get("pm2_5"), env["pollutants"].get("pm10"))
        aqi_calculated = us_aqi is not None

    aqi_info = classify_us_aqi(us_aqi)
    dominant = identify_dominant_pollutant(env["pollutants"])
    pollutant_cards = format_pollutant_cards(env["pollutants"])
    forecast_analysis = analyze_forecast(env["hourly"], activity="walking")
    health_intel = generate_health_intelligence(us_aqi, dominant, category=category, forecast_analysis=forecast_analysis)
    daily_plan = build_daily_air_action_plan(city, us_aqi, dominant, forecast_analysis, category=category)
    env_score = compute_city_environmental_score(us_aqi, env["pollutants"])

    # Persist snapshot for analytics & spike history
    save_snapshot(
        current_app.config["DATABASE_PATH"],
        {
            "city": city,
            "latitude": env["coordinates"]["latitude"],
            "longitude": env["coordinates"]["longitude"],
            "us_aqi": us_aqi,
            "pm2_5": env["pollutants"].get("pm2_5"),
            "pm10": env["pollutants"].get("pm10"),
            "o3": env["pollutants"].get("ozone"),
            "no2": env["pollutants"].get("nitrogen_dioxide"),
            "so2": env["pollutants"].get("sulphur_dioxide"),
            "co": env["pollutants"].get("carbon_monoxide"),
            "temperature": env["weather"].get("temperature_c"),
            "humidity": env["weather"].get("humidity_pct"),
            "wind_speed": env["weather"].get("wind_speed_kmh"),
        },
    )

    # Evaluate active alerts for current metrics
    triggered_alerts = []
    metric_values = {
        "us_aqi": us_aqi,
        "pm2_5": env["pollutants"].get("pm2_5"),
        "pm10": env["pollutants"].get("pm10"),
    }
    for alert in list_alerts(current_app.config["DATABASE_PATH"]):
        if not alert.get("active"):
            continue
        val = metric_values.get(alert["metric"])
        if val is not None and float(val) >= float(alert["threshold"]):
            mark_alert_triggered(current_app.config["DATABASE_PATH"], alert["id"])
            triggered_alerts.append(
                {
                    "id": alert["id"],
                    "city": alert["city"],
                    "metric": alert["metric"],
                    "threshold": alert["threshold"],
                    "current_value": val,
                }
            )

    best_win = (forecast_analysis.get("activity_planner") or {}).get("recommended_windows") or []
    ai_context = {
        "city": city,
        "coordinates": env["coordinates"],
        "aqi_standard": AQI_STANDARD,
        "us_aqi": us_aqi,
        "aqi_category": aqi_info["category"],
        "pollutants": env["pollutants"],
        "dominant_pollutant": dominant,
        "weather": env["weather"],
        "best_activity_window": best_win[0] if best_win else None,
        "peak_period": forecast_analysis.get("peak_period"),
        "health_category": category,
        "activity_type": "daily overview",
    }

    # Generate concise dashboard explanation (deterministic by default to save quota, or Gemini when ?ai=1)
    if include_ai and current_app.config.get("GEMINI_API_KEY"):
        ai_summary = ask_nirikshan_ai(
            f"Give a concise air quality explanation and immediate precaution for {city}.",
            ai_context,
            api_key=current_app.config["GEMINI_API_KEY"],
            model_name=current_app.config["GEMINI_MODEL"],
            timeout_seconds=current_app.config["GEMINI_TIMEOUT"],
            daily_cap=current_app.config["GEMINI_DAILY_CAP"],
            db_path=current_app.config["DATABASE_PATH"],
        )
    else:
        from backend.services.fallback_service import generate_fallback_response

        ai_summary = generate_fallback_response(f"What does the current AQI in {city} mean?", ai_context)

    awareness_cards = list(POLLUTANT_METADATA.values())

    return api_success(
        {
            "city": city,
            "coordinates": env["coordinates"],
            "timezone": env["timezone"],
            "observation_time": env["observation_time"],
            "fetched_at": env["fetched_at"],
            "us_aqi": us_aqi,
            "aqi_calculated_fallback": aqi_calculated,
            "aqi_info": aqi_info,
            "pollutants": env["pollutants"],
            "pollutant_cards": pollutant_cards,
            "dominant_pollutant": dominant,
            "weather": env["weather"],
            "short_explanation": ai_summary,
            "health_intelligence": health_intel,
            "daily_action_plan": daily_plan,
            "forecast_summary": forecast_analysis,
            "city_environmental_score": env_score,
            "triggered_alerts": triggered_alerts,
            "awareness_cards": awareness_cards,
            "provenance": env["provenance"],
        },
        source="open-meteo",
        provenance="Live model data (Open-Meteo) + Computed by Nirikshan (rule-based)",
    )
