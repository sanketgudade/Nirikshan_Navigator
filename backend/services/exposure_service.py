"""Personal Exposure Intelligence calculator (PM2.5 µg/m³ × duration hours)."""

from typing import Dict, Optional
from backend.utils.constants import ACTIVITY_VENTILATION_FACTORS

EXPOSURE_DISCLAIMER = (
    "Exposure Indicator = concentration (µg/m³) × duration (hours). "
    "This is a relative comparison tool, not a medical dose, inhaled-mass estimate, "
    "or clinical risk score. It ignores breathing rate, lung deposition, and individual physiology."
)


def calculate_exposure(
    pm2_5: Optional[float],
    duration_hours: float,
    activity_type: str = "walking",
    location_name: str = "Selected location",
) -> Dict:
    """
    Compute relative Exposure Indicator strictly from PM2.5 (µg/m³).
    Refuses computation if PM2.5 is missing (Addendum E).
    """
    if pm2_5 is None:
        raise ValueError(
            "PM2.5 concentration (µg/m³) is unavailable for this location. "
            "Personal Exposure Indicator cannot be computed from AQI alone."
        )

    pm_val = float(pm2_5)
    dur = float(duration_hours)
    if pm_val < 0:
        raise ValueError("PM2.5 concentration cannot be negative.")
    if dur <= 0 or dur > 24:
        raise ValueError("Outdoor duration must be between 0 and 24 hours.")

    act_key = activity_type if activity_type in ACTIVITY_VENTILATION_FACTORS else "walking"
    vent_factor = ACTIVITY_VENTILATION_FACTORS[act_key]

    base_indicator = round(pm_val * dur, 2)
    activity_weighted = round(base_indicator * vent_factor, 2)

    # Compare schedules across durations and activities for user planning
    schedule_comparisons = [
        {
            "label": "Current Plan",
            "duration_hours": dur,
            "activity": act_key,
            "exposure_indicator": base_indicator,
            "activity_adjusted_index": activity_weighted,
        },
        {
            "label": "Half Duration (50% shorter outdoors)",
            "duration_hours": round(dur * 0.5, 2),
            "activity": act_key,
            "exposure_indicator": round(pm_val * dur * 0.5, 2),
            "activity_adjusted_index": round(pm_val * dur * 0.5 * vent_factor, 2),
        },
        {
            "label": "Lower-Exertion Alternative (Walking pace)",
            "duration_hours": dur,
            "activity": "walking",
            "exposure_indicator": base_indicator,
            "activity_adjusted_index": round(base_indicator * ACTIVITY_VENTILATION_FACTORS["walking"], 2),
        },
    ]

    if base_indicator <= 25:
        tier = "Relatively Low"
    elif base_indicator <= 75:
        tier = "Moderate"
    else:
        tier = "Elevated"

    strategies = [
        "Shorten continuous outdoor duration when PM2.5 is elevated.",
        "Shift outdoor workouts to forecast hours with lower modelled PM2.5.",
        "Prefer routes away from heavy traffic corridors to reduce localized peaks.",
    ]

    return {
        "location": location_name,
        "pm2_5_ug_m3": round(pm_val, 1),
        "duration_hours": round(dur, 2),
        "activity_type": act_key,
        "activity_ventilation_factor": vent_factor,
        "exposure_indicator": base_indicator,
        "exposure_unit": "µg/m³·hours",
        "activity_adjusted_index": activity_weighted,
        "relative_tier": tier,
        "schedule_comparisons": schedule_comparisons,
        "reduction_strategies": strategies,
        "formula": "Exposure Indicator = PM2.5 (µg/m³) × Duration (hours)",
        "disclaimer": EXPOSURE_DISCLAIMER,
        "provenance": "Computed by Nirikshan (rule-based) using Live model data (Open-Meteo)",
    }
