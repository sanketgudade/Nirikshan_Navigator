"""Personalized Health Intelligence and Daily Air Action Plan engine."""

from typing import Dict, List, Optional
from backend.services.aqi_service import classify_us_aqi
from backend.utils.constants import AQI_STANDARD, HEALTH_CATEGORIES


CATEGORY_GUIDANCE = {
    "general_adult": {
        "LOW": "Normal outdoor activities are generally appropriate under current conditions.",
        "MODERATE": "Outdoor activity is acceptable for most people; pay attention if unusual symptoms occur during heavy exertion.",
        "HIGH": "Reduce prolonged or strenuous outdoor exertion and prefer indoor spaces with cleaner air.",
    },
    "daily_office_commuter": {
        "LOW": "Walking, cycling, or public transit commutes are all appropriate; favor low-emission options.",
        "MODERATE": "Combine errands into one trip, prefer enclosed transit/metro during peak traffic hours, and avoid lingering at congested junctions.",
        "HIGH": "Shift to enclosed metro/bus or work remotely if feasible, combine essential trips, and consider a well-fitted N95/FFP2 mask on dusty corridors.",
    },
    "family_kids_seniors": {
        "LOW": "Family outdoor walks, school play, and senior strolls are generally appropriate.",
        "MODERATE": "Schedule kids' outdoor play and seniors' walks during the cleanest forecast window and keep sessions shorter near traffic.",
        "HIGH": "Keep young children and older adults indoors during peak smog hours, run HEPA filtration if available, and postpone outdoor errands.",
    },
    "child": {
        "LOW": "Normal outdoor play is appropriate.",
        "MODERATE": "Consider shortening prolonged high-intensity outdoor play and monitoring comfort.",
        "HIGH": "Move active play indoors and limit prolonged outdoor exposure.",
    },
    "older_adult": {
        "LOW": "Routine outdoor walks and errands are generally appropriate.",
        "MODERATE": "Consider lighter pacing outdoors and avoid busy roadside corridors.",
        "HIGH": "Limit prolonged outdoor time and postpone vigorous outdoor activity.",
    },
    "outdoor_worker": {
        "LOW": "Standard outdoor work routines are appropriate; stay hydrated.",
        "MODERATE": "Schedule heavier physical tasks during lower-pollution forecast hours when possible and take shaded breaks.",
        "HIGH": "Minimize continuous heavy exertion, rotate tasks indoors if feasible, and follow workplace health guidance.",
    },
    "frequent_exerciser": {
        "LOW": "Favorable US AQI range for outdoor running or cycling.",
        "MODERATE": "Consider shifting high-intensity training to the cleanest forecast window or reducing duration near traffic.",
        "HIGH": "Shift workouts indoors or replace intense cardio with low-exertion indoor mobility.",
    },
    "respiratory_sensitive": {
        "LOW": "Conditions are generally favorable; keep routine preventive plans handy as advised by your clinician.",
        "MODERATE": "Consider reducing prolonged or strenuous outdoor exertion and avoiding smoke or traffic-heavy areas.",
        "HIGH": "Limit outdoor exposure, keep indoor air cleaner, and follow your personal healthcare guidance.",
    },
    "cardiovascular_sensitive": {
        "LOW": "Conditions are generally favorable for routine light-to-moderate activity.",
        "MODERATE": "Consider moderating strenuous outdoor activity and avoiding congested roadways.",
        "HIGH": "Avoid strenuous outdoor exertion, remain indoors during peak hours, and follow applicable public-health advice.",
    },
}


def generate_health_intelligence(
    us_aqi: Optional[int],
    dominant_pollutant: Dict,
    category: str = "general_adult",
    forecast_analysis: Optional[Dict] = None,
) -> Dict:
    """
    Generate LOW / MODERATE / HIGH recommendations strictly using US EPA AQI thresholds.
    Never mixes CPCB thresholds with US AQI.
    """
    cat_key = category if category in HEALTH_CATEGORIES else "general_adult"
    cat_label = HEALTH_CATEGORIES[cat_key]
    aqi_info = classify_us_aqi(us_aqi)

    if us_aqi is None:
        return {
            "category": cat_key,
            "category_label": cat_label,
            "aqi_standard": AQI_STANDARD,
            "us_aqi": None,
            "risk_level": "UNKNOWN",
            "level_summary": "Current US AQI is unavailable. Retry data retrieval before planning intense outdoor activity.",
            "general_precautions": ["Verify local air quality readings before extended outdoor exertion."],
            "exercise_recommendation": "Unavailable until live US AQI data is retrieved.",
            "protective_actions": ["Check forecast availability and retry connection."],
            "activity_modifications": [],
            "public_health_guidance": "General informational guidance only — not a medical service.",
            "disclaimer": "This module provides general informational guidance and is not a medical service or diagnosis.",
        }

    # Three recommendation levels aligned with US EPA AQI breakpoints
    if us_aqi <= 50:
        level = "LOW"
        level_summary = "Normal activities may be appropriate based on current US AQI conditions."
        exercise_rec = "Outdoor walking, running, and cycling are generally appropriate."
        precautions = [
            "Stay hydrated and choose routes away from heavy idling traffic when possible.",
            "Keep checking forecast updates if conditions vary across the day.",
        ]
        protective = ["Standard indoor ventilation is suitable when outdoor US AQI stays in the Good range."]
        modifications = ["No major activity restrictions indicated by current US AQI."]
    elif us_aqi <= 150:
        level = "MODERATE"
        level_summary = "Consider reducing prolonged or strenuous outdoor activities if you are in a sensitive group."
        exercise_rec = (
            "Moderate outdoor activity is reasonable for most adults, while sensitive groups should "
            "reduce duration or intensity."
        )
        precautions = [
            "Avoid exercising directly alongside congested roadways.",
            "Monitor comfort levels if engaged in prolonged vigorous exertion.",
        ]
        protective = [
            "Prefer lower-AQI forecast hours for outdoor errands or exercise.",
            "If using a well-fitting particulate mask (e.g., N95/FFP2) in dusty corridors, note it helps reduce particle intake but does not eliminate exposure.",
        ]
        modifications = [
            "Swap long outdoor runs for shorter sessions or cleaner morning/evening windows.",
            "Sensitive groups: take more frequent breaks indoors.",
        ]
    else:
        level = "HIGH"
        level_summary = "Consider limiting prolonged outdoor exposure and following applicable public-health advice."
        exercise_rec = "Move vigorous workouts indoors and limit prolonged outdoor exertion."
        precautions = [
            "Keep doors and windows closed during peak outdoor pollution hours.",
            "Avoid outdoor burning, dusty areas, and heavy traffic corridors.",
        ]
        protective = [
            "If indoor filtration (HEPA purifier) is available, run it in primary living spaces.",
            "If outdoor travel is unavoidable, reduce duration and note that masks reduce—but do not eliminate—exposure.",
        ]
        modifications = [
            "Reschedule outdoor sports and strenuous tasks until forecast US AQI improves.",
            "Children, older adults, and sensitive individuals should prioritize indoor activities.",
        ]

    personalized_note = CATEGORY_GUIDANCE[cat_key][level]
    dom_label = dominant_pollutant.get("label")
    if dom_label and dom_label != "Unavailable":
        precautions.append(f"Primary tracked contributor: {dom_label}. {dominant_pollutant.get('precautions', '')}")

    best_win = None
    if forecast_analysis:
        windows = (forecast_analysis.get("activity_planner") or {}).get("recommended_windows") or []
        if windows:
            best_win = windows[0]

    return {
        "category": cat_key,
        "category_label": cat_label,
        "aqi_standard": AQI_STANDARD,
        "us_aqi": us_aqi,
        "aqi_category": aqi_info["category"],
        "risk_level": level,
        "level_summary": level_summary,
        "personalized_guidance": personalized_note,
        "general_precautions": precautions,
        "exercise_recommendation": exercise_rec,
        "protective_actions": protective,
        "activity_modifications": modifications,
        "suggested_window": best_win,
        "public_health_guidance": (
            "Aligned with US EPA AQI guidance bands (0–50 Good, 51–100 Moderate, "
            "101–150 Unhealthy for Sensitive Groups, 151+ Unhealthy/Very Unhealthy/Hazardous)."
        ),
        "disclaimer": (
            "General informational public-health guidance only. This is not a medical service, "
            "diagnosis, or clinical advice."
        ),
    }


def build_daily_air_action_plan(
    city: str,
    us_aqi: Optional[int],
    dominant_pollutant: Dict,
    forecast_analysis: Optional[Dict],
    category: str = "general_adult",
) -> Dict:
    """
    Generate a data-dependent Morning / Afternoon / Evening daily air action plan.
    """
    hourly = (forecast_analysis or {}).get("hourly_24h") or []

    def _window_avg(start_h: int, end_h: int) -> Optional[int]:
        vals = []
        for row in hourly:
            ts = str(row.get("time", ""))
            if len(ts) >= 13 and ts[11:13].isdigit():
                hr = int(ts[11:13])
                if start_h <= hr < end_h and row.get("us_aqi") is not None:
                    vals.append(row["us_aqi"])
        return round(sum(vals) / len(vals)) if vals else None

    morning_aqi = _window_avg(6, 12)
    afternoon_aqi = _window_avg(12, 18)
    evening_aqi = _window_avg(18, 24)

    def _slot_advice(slot_name: str, slot_aqi: Optional[int], fallback_aqi: Optional[int]) -> Dict:
        eff = slot_aqi if slot_aqi is not None else fallback_aqi
        basis = "forecast window" if slot_aqi is not None else "current reading"
        if eff is None:
            return {
                "period": slot_name,
                "projected_us_aqi": None,
                "action": f"Refresh Open-Meteo data before planning {slot_name.lower()} outdoor activity.",
            }
        if eff <= 50:
            action = f"Projected US AQI ~{eff} ({basis}): favorable period for outdoor walking, commuting, or ventilation."
        elif eff <= 100:
            action = f"Projected US AQI ~{eff} ({basis}): suitable for routine travel; sensitive groups should pace strenuous exertion."
        elif eff <= 150:
            action = f"Projected US AQI ~{eff} ({basis}): keep outdoor exercise brief, avoid congested roads, and limit prolonged exposure for sensitive groups."
        else:
            action = f"Projected US AQI ~{eff} ({basis}): prefer indoor activities, keep windows closed, and postpone strenuous outdoor tasks."
        return {"period": slot_name, "projected_us_aqi": eff, "action": action}

    dom = dominant_pollutant.get("label") or "tracked pollutants"
    return {
        "city": city,
        "category": HEALTH_CATEGORIES.get(category, "General Adult"),
        "dominant_pollutant": dom,
        "slots": [
            _slot_advice("Morning (06:00–12:00)", morning_aqi, us_aqi),
            _slot_advice("Afternoon (12:00–18:00)", afternoon_aqi, us_aqi),
            _slot_advice("Evening (18:00–24:00)", evening_aqi, us_aqi),
        ],
        "provenance": "Computed by Nirikshan (rule-based) from Forecast (Open-Meteo)",
    }
