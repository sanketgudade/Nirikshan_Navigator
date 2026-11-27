"""EcoImpact Tracker — CO2 savings calculations using documented UK DEFRA 2023 emission factors."""

from datetime import datetime, timedelta, timezone
from typing import Dict, List
from backend.utils.constants import CO2_G_PER_KM, CO2_METHODOLOGY

BASELINE_CAR_G_PER_KM = CO2_G_PER_KM["car"]  # 192 g CO2/km (UK DEFRA 2023)


def calculate_co2_savings(activity_type: str, distance_km: float) -> Dict:
    """
    Calculate estimated CO2 avoided vs. average petrol car:
    Savings = (car_factor - chosen_mode_factor) * distance_km
    """
    if activity_type not in CO2_G_PER_KM or activity_type == "car":
        raise ValueError("Activity type must be one of: bus, metro, cycle, walk, carpool.")
    if distance_km <= 0 or distance_km > 2000:
        raise ValueError("Distance must be between 0 and 2000 km.")

    mode_factor = CO2_G_PER_KM[activity_type]
    co2_saved_g = round((BASELINE_CAR_G_PER_KM - mode_factor) * float(distance_km), 1)
    mode_emissions_g = round(mode_factor * float(distance_km), 1)

    return {
        "activity_type": activity_type,
        "distance_km": round(float(distance_km), 2),
        "baseline_car_g_per_km": BASELINE_CAR_G_PER_KM,
        "chosen_mode_g_per_km": mode_factor,
        "co2_saved_g": co2_saved_g,
        "co2_saved_kg": round(co2_saved_g / 1000.0, 3),
        "chosen_mode_emissions_g": mode_emissions_g,
        "formula": f"({BASELINE_CAR_G_PER_KM} - {mode_factor}) × {round(float(distance_km), 2)} km",
        "disclaimer": (
            "Estimated using published UK DEFRA 2023 emission factors — "
            "not directly measured tailpipe emissions."
        ),
    }


def summarize_sustainability(activities: List[Dict], challenges: List[Dict]) -> Dict:
    """Aggregate weekly/monthly CO2 savings and sustainability progress score."""
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    total_saved_g = 0.0
    weekly_saved_g = 0.0
    monthly_saved_g = 0.0
    weekly_distance_km = 0.0
    by_mode: Dict[str, float] = {}

    for act in activities:
        saved = float(act.get("co2_saved_g") or 0.0)
        dist = float(act.get("distance_km") or 0.0)
        mode = act.get("activity_type") or "other"
        total_saved_g += saved
        by_mode[mode] = round(by_mode.get(mode, 0.0) + saved, 1)

        created_str = str(act.get("created_at") or "")
        try:
            created_dt = datetime.fromisoformat(created_str.replace(" ", "T")).replace(tzinfo=timezone.utc)
        except ValueError:
            created_dt = now

        if created_dt >= week_ago:
            weekly_saved_g += saved
            weekly_distance_km += dist
        if created_dt >= month_ago:
            monthly_saved_g += saved

    completed_challenges = sum(1 for c in challenges if c.get("completed"))
    total_challenges = len(challenges)

    # Weekly Sustainability Score (0-100): up to 70 pts from weekly CO2 saved (target 5 kg/week) + 30 pts from challenges
    co2_pts = min(70.0, (weekly_saved_g / 5000.0) * 70.0)
    chal_pts = (completed_challenges / total_challenges) * 30.0 if total_challenges else 0.0
    weekly_score = int(round(co2_pts + chal_pts))

    return {
        "total_actions": len(activities),
        "total_co2_saved_g": round(total_saved_g, 1),
        "total_co2_saved_kg": round(total_saved_g / 1000.0, 2),
        "weekly_co2_saved_kg": round(weekly_saved_g / 1000.0, 2),
        "monthly_co2_saved_kg": round(monthly_saved_g / 1000.0, 2),
        "weekly_distance_km": round(weekly_distance_km, 2),
        "weekly_sustainability_score": weekly_score,
        "completed_challenges": completed_challenges,
        "total_challenges": total_challenges,
        "by_mode_g": by_mode,
        "methodology": CO2_METHODOLOGY,
        "disclaimer": (
            "All CO₂ figures are estimates calculated using published UK DEFRA 2023 emission factors, "
            "not directly measured values."
        ),
    }
