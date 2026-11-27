"""CleanRoute AI — city-scale smart commute comparison using Haversine straight-line distance & Open-Meteo grid data."""

from typing import Any, Dict, List, Optional, Tuple
from backend.utils.constants import CO2_G_PER_KM, COMMUTE_SPEED_KMH, US_AQI_SENSITIVE_MAX
from backend.utils.helpers import haversine_km

CLEANROUTE_BANNER = (
    "Route-level pollution estimates use ~11 km grid data from Open-Meteo. "
    "This is a city-scale approximation, not street-level measurement."
)

EXPOSURE_WEIGHT = 0.45
CO2_WEIGHT = 0.35
TIME_WEIGHT = 0.20
MAX_FEASIBLE_WALK_KM = 5.0
MAX_FEASIBLE_CYCLE_KM = 18.0
MIN_EFFECTIVE_TRIP_KM = 0.2

MODE_LABELS: Dict[str, str] = {
    "walk": "Walking",
    "cycle": "Cycling",
    "metro": "Metro / Rail",
    "bus": "Public Bus",
    "carpool": "Carpool (2 occupants)",
    "car": "Solo Petrol Car",
}

MODE_ENCLOSURE: Dict[str, float] = {
    "walk": 1.0,
    "cycle": 1.15,
    "bus": 0.75,
    "metro": 0.65,
    "carpool": 0.70,
    "car": 0.70,
}

STATIC_MODE_TRADEOFFS: Dict[str, str] = {
    "car": "Highest estimated tailpipe CO₂ emissions per km (192 g/km, UK DEFRA 2023).",
    "metro": "Lowest motorized CO₂ per km (41 g/km) and faster average travel speed where rail exists.",
    "bus": "Lower per-passenger emissions (82 g/km) than solo driving; subject to road traffic.",
    "carpool": "Shares emissions across occupants compared with solo car travel.",
    "walk": "Zero tailpipe emissions; open-air exposure depends on roadside conditions.",
    "cycle": "Zero tailpipe emissions; faster active mode for short-to-medium urban trips.",
}


def _evaluate_feasibility_and_tradeoff(
    mode: str, straight_km: float, base_score: float, us_aqi: Optional[int]
) -> Tuple[bool, float, str]:
    """Adjust score for practical walk/cycle distances and select human-readable trade-off."""
    if mode == "walk" and straight_km > MAX_FEASIBLE_WALK_KM:
        return False, round(base_score * 0.5, 1), "Long straight-line distance for walking."
    if mode == "cycle" and straight_km > MAX_FEASIBLE_CYCLE_KM:
        return False, round(base_score * 0.65, 1), "Extended distance for routine urban cycling."
    if mode in ("walk", "cycle") and us_aqi is not None and us_aqi > US_AQI_SENSITIVE_MAX:
        return True, base_score, "Elevated US AQI increases outdoor inhalation compared with enclosed transit."
    return True, base_score, STATIC_MODE_TRADEOFFS.get(mode, "")


def _score_commute_mode(
    mode: str,
    speed_kmh: float,
    effective_km: float,
    straight_km: float,
    pm2_5: Optional[float],
    us_aqi: Optional[int],
) -> Dict[str, Any]:
    """Compute time, CO2, relative exposure, and composite score for one commute mode."""
    duration_hr = effective_km / speed_kmh
    duration_min = round(duration_hr * 60)

    co2_g = round(CO2_G_PER_KM[mode] * effective_km, 1)
    car_co2_g = round(CO2_G_PER_KM["car"] * effective_km, 1)
    co2_saved_vs_car_g = round(max(0.0, car_co2_g - co2_g), 1)
    rel_exposure = round(pm2_5 * duration_hr * MODE_ENCLOSURE[mode], 2) if pm2_5 is not None else None

    co2_norm = max(0.0, 100.0 - (CO2_G_PER_KM[mode] / CO2_G_PER_KM["car"]) * 100.0)
    time_norm = max(0.0, min(100.0, 100.0 - (duration_min / 90.0) * 100.0))

    if rel_exposure is not None:
        exp_norm = max(0.0, 100.0 - min(100.0, rel_exposure * 1.5))
        raw_score = round(EXPOSURE_WEIGHT * exp_norm + CO2_WEIGHT * co2_norm + TIME_WEIGHT * time_norm, 1)
    else:
        raw_score = round(0.65 * co2_norm + 0.35 * time_norm, 1)

    feasible, final_score, tradeoff = _evaluate_feasibility_and_tradeoff(
        mode, straight_km, raw_score, us_aqi
    )
    return {
        "mode": mode,
        "label": MODE_LABELS[mode],
        "feasible": feasible,
        "estimated_time_min": duration_min,
        "co2_emissions_g": co2_g,
        "co2_saved_vs_car_g": co2_saved_vs_car_g,
        "relative_exposure_index": rel_exposure,
        "score": final_score,
        "tradeoff": tradeoff,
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
) -> Dict[str, Any]:
    """
    Compare commute alternatives using Haversine straight-line distance,
    approximate travel time, relative city-scale exposure indicator, and UK DEFRA 2023 CO2 impact.
    """
    straight_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)
    effective_km = max(straight_km, MIN_EFFECTIVE_TRIP_KM)

    options: List[Dict[str, Any]] = [
        _score_commute_mode(mode, speed, effective_km, straight_km, pm2_5, us_aqi)
        for mode, speed in COMMUTE_SPEED_KMH.items()
    ]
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
