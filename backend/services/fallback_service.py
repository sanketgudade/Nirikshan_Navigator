"""Deterministic rule-based Nirikshan AI Assistant fallback when Gemini is unavailable."""

from typing import Dict, Optional
from backend.services.aqi_service import classify_us_aqi
from backend.utils.constants import AQI_STANDARD_LABEL, AQI_STANDARD_NOTE, POLLUTANT_METADATA


def generate_fallback_response(question: str, context: Dict) -> Dict:
    """
    Produce a structured, verified response using rule-based environmental intelligence.
    Never invents environmental readings or claims medical diagnosis.
    """
    q_lower = (question or "").lower()
    city = context.get("city") or "Selected location"
    us_aqi = context.get("us_aqi")
    pollutants = context.get("pollutants") or {}
    weather = context.get("weather") or {}
    dominant = context.get("dominant_pollutant") or {}
    best_window = context.get("best_activity_window")
    activity_type = context.get("activity_type") or "outdoor activity"

    aqi_info = classify_us_aqi(us_aqi)
    dom_label = dominant.get("label") or "Unavailable"
    dom_val = dominant.get("value")
    dom_unit = dominant.get("unit") or ""

    if us_aqi is None:
        situation = f"Live Open-Meteo US AQI data for {city} is currently unavailable."
        direct = (
            f"I cannot verify current air quality for {city} right now because live readings "
            "are unavailable. Please retry fetching data before planning strenuous outdoor activity."
        )
        risk_level = "unknown"
    else:
        situation = (
            f"{city} currently has a {AQI_STANDARD_LABEL} of {us_aqi} ({aqi_info['category']}). "
            f"{aqi_info['interpretation']}"
        )
        if dom_label != "Unavailable" and dom_val is not None:
            situation += f" Highest relative pollutant: {dom_label} ({dom_val} {dom_unit})."
        risk_level = aqi_info["risk_level"].lower()

        if any(w in q_lower for w in ["jog", "run", "exercise", "walk", "play", "cycle", "outdoor"]):
            if us_aqi <= 50:
                direct = (
                    f"Yes, current {AQI_STANDARD_LABEL} ({us_aqi}, Good) in {city} is generally suitable "
                    f"for {activity_type} based on modelled Open-Meteo data."
                )
            elif us_aqi <= 100:
                direct = (
                    f"Moderate conditions in {city} ({AQI_STANDARD_LABEL} {us_aqi}): {activity_type} is "
                    "acceptable for most adults, though sensitive groups should consider shorter or lighter sessions."
                )
            elif us_aqi <= 150:
                direct = (
                    f"Caution advised in {city} ({AQI_STANDARD_LABEL} {us_aqi}, Unhealthy for Sensitive Groups): "
                    "sensitive individuals and children should limit prolonged or vigorous outdoor exertion."
                )
            else:
                direct = (
                    f"Outdoor strenuous exercise is not advisable right now in {city} ({AQI_STANDARD_LABEL} "
                    f"{us_aqi}, {aqi_info['category']}). Consider moving {activity_type} indoors."
                )
        elif "indoor" in q_lower:
            if us_aqi > 100:
                direct = (
                    f"With outdoor {AQI_STANDARD_LABEL} at {us_aqi} in {city}, keep windows mostly closed "
                    "during peak hours, run kitchen exhaust while cooking, and avoid indoor smoke."
                )
            else:
                direct = (
                    f"With outdoor {AQI_STANDARD_LABEL} at {us_aqi} ({aqi_info['category']}), brief "
                    "cross-ventilation is helpful alongside damp-dusting and using cooking exhaust."
                )
        elif any(w in q_lower for w in ["commute", "transport", "travel", "bus", "metro", "car", "cycle"]):
            direct = (
                "For lower emissions and reduced roadside particle intake during elevated pollution, "
                "metro/rail or closed-window public transit helps reduce direct tailpipe emissions per passenger "
                "compared with solo driving."
            )
        elif any(w in q_lower for w in ["pm2.5", "pm10", "ozone", "o3", "no2", "so2", "co", "pollutant", "dominat"]):
            if dom_label != "Unavailable":
                direct = (
                    f"{dom_label} is currently the primary contributing pollutant in {city}"
                    + (f" at {dom_val} {dom_unit}." if dom_val is not None else ".")
                )
            else:
                direct = "Pollutant breakdown is currently incomplete from the upstream feed."
        else:
            direct = f"In {city}, current {AQI_STANDARD_LABEL} is {us_aqi} ({aqi_info['category']}). {aqi_info['interpretation']}"

    # Pollutant explanation
    pollutant_explanation = dominant.get("explanation") or (
        "PM2.5 refers to fine inhalable particles ≤2.5 µm; check individual pollutant cards for details."
    )
    for key, meta in POLLUTANT_METADATA.items():
        if meta["label"].lower().replace("₂", "2").replace("₃", "3") in q_lower or key.replace("_", "") in q_lower:
            val = pollutants.get(key)
            val_text = f"{val} {meta['unit']}" if val is not None else "Not available"
            pollutant_explanation = (
                f"{meta['full_name']} ({meta['label']}): current reading is {val_text}. "
                f"{meta['summary']} Common sources: {meta['sources']}"
            )
            break

    recommendations = []
    if us_aqi is not None and us_aqi <= 50:
        recommendations = [
            "Outdoor activities and routine window ventilation are appropriate under current conditions.",
            "Choose greener or quieter streets away from idling vehicle exhaust when walking or jogging.",
        ]
    elif us_aqi is not None and us_aqi <= 150:
        recommendations = [
            "Prefer lower-AQI forecast hours for prolonged outdoor exercise.",
            "Avoid busy arterial roads and limit intense outdoor exertion if you are in a sensitive group.",
            "Ensure kitchen exhaust ventilation indoors and reduce dust resuspension.",
        ]
    else:
        recommendations = [
            "Limit prolonged outdoor exertion and shift workouts indoors where possible.",
            "Keep windows closed during elevated outdoor pollution and run HEPA filtration if available.",
            "Follow general public-health guidance; well-fitted particulate masks can help reduce—but never eliminate—exposure.",
        ]

    window_text = None
    if isinstance(best_window, dict) and best_window.get("hour_label"):
        window_text = (
            f"Comparatively lower forecast {AQI_STANDARD_LABEL} ({best_window.get('us_aqi')}) "
            f"around {best_window.get('hour_label')}."
        )

    data_used = [f"Location: {city}"]
    if us_aqi is not None:
        data_used.append(f"{AQI_STANDARD_LABEL}: {us_aqi} ({aqi_info['category']})")
    if pollutants.get("pm2_5") is not None:
        data_used.append(f"PM2.5: {pollutants['pm2_5']} µg/m³")
    if pollutants.get("pm10") is not None:
        data_used.append(f"PM10: {pollutants['pm10']} µg/m³")
    if weather.get("wind_speed_kmh") is not None:
        data_used.append(f"Wind speed: {weather['wind_speed_kmh']} km/h")

    return {
        "direct_answer": direct,
        "summary": situation,
        "risk_level": risk_level,
        "dominant_pollutant": dom_label,
        "pollutant_explanation": pollutant_explanation,
        "recommendations": recommendations,
        "suggested_action": recommendations[0],
        "best_activity_window": window_text,
        "reasoning": (
            "Generated using Nirikshan Navigator's deterministic rule engine from retrieved Open-Meteo "
            "modelled air quality and weather context."
        ),
        "data_used": data_used,
        "confidence": "moderate",
        "confidence_reason": (
            "Deterministic interpretation of ~11 km grid-level Open-Meteo data; "
            "hyperlocal street conditions may differ."
        ),
        "limitations": [
            AQI_STANDARD_NOTE,
            "Open-Meteo data represents ~11 km atmospheric model estimates, not street-level sensors.",
            "General informational guidance only — not medical advice or diagnosis.",
        ],
        "used_fallback": True,
        "assistant_mode": "Deterministic Rule-Based Fallback",
    }
