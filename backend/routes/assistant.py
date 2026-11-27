"""Nirikshan AI Assistant chat and conversation history endpoints."""

from flask import Blueprint, current_app, request
from backend.models.database import (
    add_chat_message,
    clear_chat_history,
    get_chat_history,
    get_preferences,
)
from backend.routes import extract_coordinates
from backend.services.aqi_service import calculate_us_aqi_from_pm, classify_us_aqi, identify_dominant_pollutant
from backend.services.forecast_service import analyze_forecast
from backend.services.gemini_service import ask_nirikshan_ai
from backend.services.open_meteo_service import OpenMeteoError, fetch_environmental_data
from backend.utils.constants import AQI_STANDARD
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text

assistant_bp = Blueprint("assistant_api", __name__)


@assistant_bp.post("/api/assistant/chat")
def api_assistant_chat():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    question = sanitize_text(body.get("message"), max_length=600)
    if not question or len(question) < 2:
        return api_error("INVALID_INPUT", "Please enter a question (at least 2 characters).", 400)

    lat, lon, city, err = extract_coordinates(allow_default=True)
    if err:
        return api_error("INVALID_INPUT", err, 400)

    prefs = get_preferences(current_app.config["DATABASE_PATH"])
    user_ctx = body.get("context") if isinstance(body.get("context"), dict) else {}
    health_cat = sanitize_text(
        body.get("health_category") or user_ctx.get("health_category") or prefs.get("health_category") or "general_adult",
        50,
    )
    activity_type = sanitize_text(
        body.get("activity_type") or user_ctx.get("activity_type") or "outdoor activity",
        60,
    )

    # Always retrieve live Open-Meteo context on the backend so AI never hallucinates readings
    us_aqi = None
    pollutants = {}
    weather = {}
    dominant = {"label": "Unavailable", "explanation": ""}
    best_win = None
    peak_period = None
    aqi_category = "Unavailable"

    try:
        env = fetch_environmental_data(
            lat,
            lon,
            aq_url=current_app.config["OPEN_METEO_AQ_URL"],
            weather_url=current_app.config["OPEN_METEO_WEATHER_URL"],
            timeout=current_app.config["OPEN_METEO_TIMEOUT"],
            use_cache=current_app.config["CACHE_TTL_SECONDS"] > 0,
        )
        us_aqi = env["us_aqi"]
        if us_aqi is None:
            us_aqi = calculate_us_aqi_from_pm(env["pollutants"].get("pm2_5"), env["pollutants"].get("pm10"))
        aqi_info = classify_us_aqi(us_aqi)
        aqi_category = aqi_info["category"]
        pollutants = env["pollutants"]
        weather = env["weather"]
        dominant = identify_dominant_pollutant(pollutants)
        fc = analyze_forecast(env["hourly"], activity="walking")
        wins = (fc.get("activity_planner") or {}).get("recommended_windows") or []
        best_win = wins[0] if wins else None
        peak_period = fc.get("peak_period")
    except OpenMeteoError:
        pass

    ai_context = {
        "city": city,
        "coordinates": {"latitude": lat, "longitude": lon},
        "aqi_standard": AQI_STANDARD,
        "us_aqi": us_aqi,
        "aqi_category": aqi_category,
        "pollutants": pollutants,
        "dominant_pollutant": dominant,
        "weather": weather,
        "best_activity_window": best_win,
        "peak_period": peak_period,
        "health_category": health_cat,
        "activity_type": activity_type,
    }

    db_path = current_app.config["DATABASE_PATH"]
    add_chat_message(db_path, "user", question, city=city)

    ai_result = ask_nirikshan_ai(
        question=question,
        context=ai_context,
        api_key=current_app.config.get("GEMINI_API_KEY", ""),
        model_name=current_app.config.get("GEMINI_MODEL", "gemini-2.0-flash"),
        timeout_seconds=current_app.config.get("GEMINI_TIMEOUT", 10),
        daily_cap=current_app.config.get("GEMINI_DAILY_CAP", 200),
        db_path=db_path,
    )

    add_chat_message(
        db_path,
        "assistant",
        ai_result["direct_answer"],
        city=city,
        used_fallback=ai_result.get("used_fallback", True),
        metadata=ai_result,
    )

    return api_success(
        ai_result,
        source="gemini" if not ai_result.get("used_fallback") else "nirikshan-fallback",
        provenance=(
            "Explainable AI (Gemini + Open-Meteo context)"
            if not ai_result.get("used_fallback")
            else "Computed by Nirikshan (rule-based)"
        ),
    )


@assistant_bp.get("/api/assistant/history")
def api_assistant_history():
    history = get_chat_history(current_app.config["DATABASE_PATH"])
    return api_success({"messages": history}, provenance="SQLite chat history")


@assistant_bp.delete("/api/assistant/history")
def api_assistant_clear():
    clear_chat_history(current_app.config["DATABASE_PATH"])
    return api_success({"cleared": True}, provenance="SQLite chat history")
