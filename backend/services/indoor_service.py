"""Indoor Air Guardian — rule-based indoor air quality advisory system."""

from typing import Dict, List, Optional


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
    risk_points = 0
    priorities: List[str] = []

    if outdoor_us_aqi is not None:
        if outdoor_us_aqi > 150:
            risk_points += 3
        elif outdoor_us_aqi > 100:
            risk_points += 2
        elif outdoor_us_aqi > 50:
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

    if risk_points >= 6:
        advisory_level = "HIGH ATTENTION"
    elif risk_points >= 3:
        advisory_level = "MODERATE ATTENTION"
    else:
        advisory_level = "GOOD PRACTICES"

    # Window & ventilation timing based on outdoor US AQI
    if outdoor_us_aqi is None:
        window_guidance = (
            "Outdoor US AQI is currently unavailable; refresh outdoor readings before scheduling extended window ventilation."
        )
    elif outdoor_us_aqi <= 50:
        window_guidance = (
            f"Outdoor US AQI is Good ({outdoor_us_aqi}). Cross-ventilate rooms for 15–30 minutes when traffic is light."
        )
    elif outdoor_us_aqi <= 100:
        window_guidance = (
            f"Outdoor US AQI is Moderate ({outdoor_us_aqi}). Prefer brief ventilation during cleaner morning/off-peak hours."
        )
    else:
        window_guidance = (
            f"Outdoor US AQI is elevated ({outdoor_us_aqi}). Keep street-facing windows mostly closed and ventilate briefly only when forecast US AQI dips."
        )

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
        "air_filter_maintenance": (
            "Run your HEPA purifier continuously on medium/auto during high outdoor AQI and inspect pre-filters monthly."
            if filtration_available == "hepa"
            else (
                "Clean AC/mesh filters every 2–4 weeks; note basic AC mesh does not capture fine PM2.5 like HEPA."
                if filtration_available == "ac_basic"
                else "If feasible in high-pollution seasons, a portable true-HEPA purifier sized to the room helps reduce fine indoor particles."
            )
        ),
        "window_management": (
            "Close gaps around windows facing busy roads during rush hours."
            if window_status == "open" and outdoor_us_aqi is not None and outdoor_us_aqi > 100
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
            "Advisory System Only: Nirikshan Navigator does NOT measure indoor air quality. "
            "Recommendations combine your self-reported indoor conditions with outdoor Open-Meteo estimates."
        ),
        "provenance": "Computed by Nirikshan (rule-based) + User-provided input",
    }
