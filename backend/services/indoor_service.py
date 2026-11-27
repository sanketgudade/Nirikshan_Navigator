"""Indoor Air Guardian — rule-based indoor air quality advisory system."""

from typing import Dict, List, Optional, Tuple

from backend.utils.constants import US_AQI_GOOD_MAX, US_AQI_MODERATE_MAX, US_AQI_SENSITIVE_MAX

HIGH_ATTENTION_RISK_POINTS = 6
MODERATE_ATTENTION_RISK_POINTS = 3

FILTRATION_ADVICE_MAP: Dict[str, str] = {
    "hepa": "Run your HEPA purifier continuously on medium/auto during high outdoor AQI and inspect pre-filters monthly.",
    "ac_basic": "Clean AC/mesh filters every 2–4 weeks; note basic AC mesh does not capture fine PM2.5 like HEPA.",
}
DEFAULT_FILTRATION_ADVICE = (
    "If feasible in high-pollution seasons, a portable true-HEPA purifier sized to the room helps reduce fine indoor particles."
)


def _compute_indoor_risk_level(
    outdoor_us_aqi: Optional[int],
    ventilation: str,
    cooking_frequency: str,
    smoking_exposure: str,
    dust_conditions: str,
    filtration_available: str,
) -> Tuple[str, List[str]]:
    """Compute rule-based indoor advisory risk tier and top priority actions."""
    risk_points = 0
    priorities: List[str] = []

    if outdoor_us_aqi is not None:
        if outdoor_us_aqi > US_AQI_SENSITIVE_MAX:
            risk_points += 3
        elif outdoor_us_aqi > US_AQI_MODERATE_MAX:
            risk_points += 2
        elif outdoor_us_aqi > US_AQI_GOOD_MAX:
            risk_points += 1

    if smoking_exposure in ("occasional", "frequent"):
        risk_points += 3 if smoking_exposure == "frequent" else 2
        priorities.append("Eliminating indoor tobacco or incense smoke is the highest-impact indoor action.")

    if cooking_frequency == "high":
        risk_points += 2
        priorities.append("Use a vented range hood or exhaust fan every time you cook, especially when frying.")
    elif cooking_frequency == "moderate":
        risk_points += 1

    if dust_conditions == "high":
        risk_points += 2
        priorities.append("Switch from dry sweeping to damp mopping and microfiber cloths to reduce dust resuspension.")
    elif dust_conditions == "moderate":
        risk_points += 1

    if ventilation == "poor":
        risk_points += 2

    if filtration_available == "hepa":
        risk_points = max(0, risk_points - 1)

    if risk_points >= HIGH_ATTENTION_RISK_POINTS:
        advisory_level = "HIGH ATTENTION"
    elif risk_points >= MODERATE_ATTENTION_RISK_POINTS:
        advisory_level = "MODERATE ATTENTION"
    else:
        advisory_level = "GOOD PRACTICES"

    return advisory_level, priorities


def _build_window_guidance(outdoor_us_aqi: Optional[int]) -> str:
    """Determine recommended window ventilation guidance from outdoor US AQI."""
    if outdoor_us_aqi is None:
        return (
            "Outdoor US AQI is currently unavailable; refresh outdoor readings before scheduling extended window ventilation."
        )
    if outdoor_us_aqi <= US_AQI_GOOD_MAX:
        return (
            f"Outdoor US AQI is Good ({outdoor_us_aqi}). Cross-ventilate rooms for 15–30 minutes when traffic is light."
        )
    if outdoor_us_aqi <= US_AQI_MODERATE_MAX:
        return (
            f"Outdoor US AQI is Moderate ({outdoor_us_aqi}). Prefer brief ventilation during cleaner morning/off-peak hours."
        )
    return (
        f"Outdoor US AQI is elevated ({outdoor_us_aqi}). Keep street-facing windows mostly closed and ventilate briefly only when forecast US AQI dips."
    )


def analyze_indoor_environment(
    outdoor_us_aqi: Optional[int],
    outdoor_pm2_5: Optional[float],
    ventilation: str = "moderate",
    cooking_frequency: str = "moderate",
    window_status: str = "partially_open",
    smoking_exposure: str = "none",
    dust_conditions: str = "moderate",
    cleaning_frequency: str = "weekly",
    filtration_available: str = "none",
) -> Dict:
    """
    Generate structured indoor air-quality recommendations.
    Explicitly an advisory system — never claims to measure actual indoor AQI.
    """
    advisory_level, priorities = _compute_indoor_risk_level(
        outdoor_us_aqi=outdoor_us_aqi,
        ventilation=ventilation,
        cooking_frequency=cooking_frequency,
        smoking_exposure=smoking_exposure,
        dust_conditions=dust_conditions,
        filtration_available=filtration_available,
    )
    window_guidance = _build_window_guidance(outdoor_us_aqi)

    recommendations = {
        "ventilation_timing": window_guidance,
        "cooking_exhaust": (
            "Run kitchen exhaust during and 15 minutes after cooking; cover pans when possible to cut cooking aerosol buildup."
        ),
        "smoke_reduction": (
            "Maintain a strict smoke-free indoor space and minimize incense, candles, or mosquito-coil smoke."
            if smoking_exposure != "none"
            else "Keep indoor space free of tobacco, incense, and biomass smoke."
        ),
        "dust_and_cleaning": (
            "Damp-mop floors and wipe surfaces with a wet cloth rather than dry sweeping; wash bedding regularly."
            if cleaning_frequency != "daily" or dust_conditions != "low"
            else "Continue regular damp cleaning and decluttering dust-collecting surfaces."
        ),
        "air_filter_maintenance": FILTRATION_ADVICE_MAP.get(filtration_available, DEFAULT_FILTRATION_ADVICE),
        "window_management": (
            "Close gaps around windows facing busy roads during rush hours."
            if window_status == "open" and outdoor_us_aqi is not None and outdoor_us_aqi > US_AQI_MODERATE_MAX
            else "Coordinate window opening with lower outdoor US AQI forecast windows."
        ),
        "household_habits_and_plants": (
            "Adopt low-dust household habits: leave outdoor footwear at the entrance, wet-wipe surfaces, and avoid agarbatti/mosquito-coil smoke. "
            "Indoor plants (such as snake plant, areca palm, or spider plant) add indoor greenery, though they do not replace timed cross-ventilation or HEPA filtration for fine PM2.5."
        ),
    }

    return {
        "advisory_level": advisory_level,
        "priorities": priorities or ["Maintain steady ventilation during cleaner outdoor hours and exhaust while cooking."],
        "recommendations": recommendations,
        "outdoor_context": {
            "us_aqi": outdoor_us_aqi,
            "pm2_5": outdoor_pm2_5,
        },
        "disclaimer": (
            "Advisory System Only: Nirikshan Navigator does NOT measure actual indoor air quality. "
            "Recommendations combine your self-reported indoor conditions with outdoor Open-Meteo estimates."
        ),
        "provenance": "Computed by Nirikshan (rule-based) + User-provided input",
    }
