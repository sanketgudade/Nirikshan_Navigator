"""Indoor Air Guardian advisory endpoint."""

from flask import Blueprint, current_app, request
from backend.routes import extract_coordinates
from backend.services.aqi_service import calculate_us_aqi_from_pm
from backend.services.indoor_service import analyze_indoor_environment
from backend.services.open_meteo_service import OpenMeteoError, fetch_environmental_data
from backend.utils.helpers import api_error, api_success
from backend.utils.validators import sanitize_text

indoor_bp = Blueprint("indoor_api", __name__)


@indoor_bp.post("/api/indoor/analyze")
def api_indoor_analyze():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return api_error("INVALID_INPUT", "JSON body is required.", 400)

    outdoor_us_aqi = None
    outdoor_pm25 = None

    if body.get("latitude") is not None or body.get("lat") is not None:
        lat, lon, _, err = extract_coordinates(allow_default=True)
        if err:
            return api_error("INVALID_INPUT", err, 400)
        try:
            env = fetch_environmental_data(
                lat,
                lon,
                aq_url=current_app.config["OPEN_METEO_AQ_URL"],
                weather_url=current_app.config["OPEN_METEO_WEATHER_URL"],
                timeout=current_app.config["OPEN_METEO_TIMEOUT"],
                use_cache=current_app.config["CACHE_TTL_SECONDS"] > 0,
            )
            outdoor_pm25 = env["pollutants"].get("pm2_5")
            outdoor_us_aqi = env["us_aqi"] or calculate_us_aqi_from_pm(outdoor_pm25, env["pollutants"].get("pm10"))
        except OpenMeteoError:
            pass
    else:
        if body.get("outdoor_us_aqi") is not None:
            try:
                outdoor_us_aqi = int(body["outdoor_us_aqi"])
            except (TypeError, ValueError):
                return api_error("INVALID_INPUT", "outdoor_us_aqi must be an integer.", 400)

    result = analyze_indoor_environment(
        outdoor_us_aqi=outdoor_us_aqi,
        outdoor_pm2_5=outdoor_pm25,
        ventilation=sanitize_text(body.get("ventilation") or "moderate", 30),
        cooking_frequency=sanitize_text(body.get("cooking_frequency") or "moderate", 30),
        window_status=sanitize_text(body.get("window_status") or "partially_open", 30),
        smoking_exposure=sanitize_text(body.get("smoking_exposure") or "none", 30),
        dust_conditions=sanitize_text(body.get("dust_conditions") or "moderate", 30),
        cleaning_frequency=sanitize_text(body.get("cleaning_frequency") or "weekly", 30),
        filtration_available=sanitize_text(body.get("filtration_available") or "none", 30),
    )

    return api_success(
        result,
        provenance="Computed by Nirikshan (rule-based) + User-provided input",
    )
