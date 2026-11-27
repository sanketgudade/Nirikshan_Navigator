"""CleanRoute AI — city-scale smart commute comparison using Haversine straight-line distance & Open-Meteo grid data."""

from typing import Dict, List, Optional
from backend.utils.constants import CO2_G_PER_KM, COMMUTE_SPEED_KMH
from backend.utils.helpers import haversine_km

CLEANROUTE_BANNER = (
    "Route-level pollution estimates use ~11 km grid data from Open-Meteo. "
    "This is a city-scale approximation, not street-level measurement."
)

MODE_LABELS = {
    "walk": "Walking",
    "cycle": "Cycling",
    "metro": "Metro / Rail",
    "bus": "Public Bus",
    "carpool": "Carpool (2 occupants)",
    "car": "Solo Petrol Car",
}

# Enclosure factor (approximate protection from ambient particle intrusion vs open air)
MODE_ENCLOSURE = {
    "walk": 1.0,
    "cycle": 1.15,   # higher breathing rate outdoors
    "bus": 0.75,
    "metro": 0.65,
    "carpool": 0.70,
    "car": 0.70,
}


def compare_commute_modes(
    origin_name: str,
    origin_lat: float,
    origin_lon: float,
    dest_name: str,
    dest_lat: float,
    dest_lon: float,
    pm2_5: Optional[float],
    us_aqi: Optional[int],
    preferred_mode: str = "public_transport",
) -> Dict:
    """
    Compare commute alternatives using Haversine straight-line distance,
    approximate travel time, relative city-scale exposure indicator, and UK DEFRA 2023 CO2 impact.
    """
    straight_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)
    effective_km = max(straight_km, 0.2)  # minimum 0.2 km for same-district trips

    options: List[Dict] = []
    for mode, speed in COMMUTE_SPEED_KMH.items():
        duration_hr = effective_km / speed
        duration_min = round(duration_hr * 60)

        co2_g = round(CO2_G_PER_KM[mode] * effective_km, 1)
        car_co2_g = round(CO2_G_PER_KM["car"] * effective_km, 1)
        co2_saved_vs_car_g = round(max(0.0, car_co2_g - co2_g), 1)

        if pm2_5 is not None:
            rel_exposure = round(pm2_5 * duration_hr * MODE_ENCLOSURE[mode], 2)
        else:
            rel_exposure = None

        # Transparent composite score (0-100): balances lower exposure (45%), lower CO2 (35%), practicality/time (20%)
        co2_norm = max(0.0, 100.0 - (CO2_G_PER_KM[mode] / 192.0) * 100.0)
        time_norm = max(0.0, min(100.0, 100.0 - (duration_min / 90.0) * 100.0))

        if rel_exposure is not None:
            # Penalize long open-air active modes when PM2.5 is high
            exp_norm = max(0.0, 100.0 - min(100.0, rel_exposure * 1.5))
            score = round(0.45 * exp_norm + 0.35 * co2_norm + 0.20 * time_norm, 1)
        else:
            score = round(0.65 * co2_norm + 0.35 * time_norm, 1)

        # Practical distance cap penalty for walking (>5 km) or cycling (>18 km)
        feasible = True
        tradeoff = ""
        if mode == "walk" and straight_km > 5.0:
            feasible = False
            score = round(score * 0.5, 1)
            tradeoff = "Long straight-line distance for walking."
        elif mode == "cycle" and straight_km > 18.0:
            feasible = False
            score = round(score * 0.65, 1)
            tradeoff = "Extended distance for routine urban cycling."
        elif mode in ("walk", "cycle") and us_aqi is not None and us_aqi > 150:
            tradeoff = "Elevated US AQI increases outdoor inhalation compared with enclosed transit."
        elif mode == "car":
            tradeoff = "Highest estimated tailpipe CO₂ emissions per km (192 g/km, UK DEFRA 2023)."
        elif mode == "metro":
            tradeoff = "Lowest motorized CO₂ per km (41 g/km) and faster average travel speed where rail exists."
        elif mode == "bus":
            tradeoff = "Lower per-passenger emissions (82 g/km) than solo driving; subject to road traffic."
        else:
            tradeoff = "Shares emissions across occupants compared with solo car travel."

        options.append(
            {
                "mode": mode,
                "label": MODE_LABELS[mode],
                "feasible": feasible,
                "estimated_time_min": duration_min,
                "co2_emissions_g": co2_g,
                "co2_saved_vs_car_g": co2_saved_vs_car_g,
                "relative_exposure_index": rel_exposure,
                "score": score,
                "tradeoff": tradeoff,
            }
        )

    options.sort(key=lambda x: x["score"], reverse=True)
    recommended = options[0]
    limitations = [
        CLEANROUTE_BANNER,
        "Straight-line distance is computed with the Haversine formula; no external street routing engine is used.",
        "Metro/bus availability depends on local transit coverage.",
    ]
    if pm2_5 is not None:
        why_rec = (
            f"{recommended['label']} scored highest ({recommended['score']}/100) by balancing "
            "city-scale exposure estimate, estimated travel time, and UK DEFRA 2023 CO₂ impact."
        )
    else:
        why_rec = (
            f"{recommended['label']} scored highest ({recommended['score']}/100) using UK DEFRA 2023 "
            "CO₂ intensity and estimated travel time; PM2.5 exposure comparison was unavailable."
        )
        limitations.append("Midpoint PM2.5 concentration was unavailable, so relative exposure was omitted from scoring.")

    return {
        "origin": {"name": origin_name, "latitude": origin_lat, "longitude": origin_lon},
        "destination": {"name": dest_name, "latitude": dest_lat, "longitude": dest_lon},
        "straight_line_distance_km": straight_km,
        "distance_label": "straight-line distance (Haversine formula)",
        "preferred_mode": preferred_mode,
        "air_quality_context": {
            "us_aqi": us_aqi,
            "pm2_5": pm2_5,
            "provenance": "Live model data (Open-Meteo)",
        },
        "recommended": recommended,
        "why_recommended": why_rec,
        "options": options,
        "scoring_algorithm": (
            "Weighted transparent score: 45% relative city-scale exposure estimate, "
            "35% CO₂ intensity (UK DEFRA 2023), 20% estimated travel time (Haversine distance / typical urban speed), "
            "with feasibility adjustment for long walk (>5 km) or cycle (>18 km) trips."
        ),
        "banner": CLEANROUTE_BANNER,
        "limitations": limitations,
    }
