"""US EPA AQI classification, sub-index fallback calculation, dominant pollutant, and City Environmental Score."""

from typing import Any, Dict, List, Optional, Tuple
from backend.utils.constants import (
    AQI_STANDARD,
    AQI_STANDARD_LABEL,
    AQI_STANDARD_NOTE,
    PM10_BREAKPOINTS,
    PM25_BREAKPOINTS,
    POLLUTANT_METADATA,
    US_EPA_CATEGORIES,
)

SCORE_WEIGHTS = {
    "us_aqi": 0.50,
    "pm2_5": 0.25,
    "pm10": 0.15,
    "gases": 0.10,
}
SCORE_CAPS = {
    "us_aqi": 300.0,
    "pm2_5": 150.0,
    "pm10": 250.0,
    "nitrogen_dioxide": 200.0,
    "ozone": 240.0,
}


def _linear_aqi(conc: Optional[float], breakpoints: List[Tuple[float, float, int, int]]) -> Optional[int]:
    """Compute US EPA linear sub-index from concentration breakpoints."""
    if conc is None or conc < 0:
        return None
    for c_low, c_high, i_low, i_high in breakpoints:
        if c_low <= conc <= c_high:
            return int(round(((i_high - i_low) / (c_high - c_low)) * (conc - c_low) + i_low))
    if conc > breakpoints[-1][1]:
        return 500
    return None


def _normalize_sub_score(value: Optional[float], cap: float) -> Optional[float]:
    """Linearly normalize a pollutant or AQI reading into a 0-100 cleanliness score."""
    if value is None:
        return None
    return max(0.0, min(100.0, 100.0 - (float(value) / cap) * 100.0))


def calculate_us_aqi_from_pm(pm2_5: Optional[float], pm10: Optional[float]) -> Optional[int]:
    """Fallback US EPA AQI calculation using PM2.5 / PM10 if Open-Meteo us_aqi is missing."""
    candidates: List[int] = []
    if pm2_5 is not None:
        val = _linear_aqi(round(float(pm2_5), 1), PM25_BREAKPOINTS)
        if val is not None:
            candidates.append(val)
    if pm10 is not None:
        val = _linear_aqi(round(float(pm10), 0), PM10_BREAKPOINTS)
        if val is not None:
            candidates.append(val)
    return max(candidates) if candidates else None


def classify_us_aqi(us_aqi: Optional[int]) -> Dict[str, Any]:
    """Return US EPA AQI category, color, risk level, and interpretation."""
    if us_aqi is None:
        return {
            "us_aqi": None,
            "aqi_standard": AQI_STANDARD,
            "aqi_label": AQI_STANDARD_LABEL,
            "aqi_standard_note": AQI_STANDARD_NOTE,
            "category": "Unavailable",
            "color": "#64748B",
            "risk_level": "UNKNOWN",
            "interpretation": "US AQI reading is currently unavailable from the data source.",
        }

    band = next(
        (b for b in US_EPA_CATEGORIES if b["min"] <= us_aqi <= b["max"]),
        US_EPA_CATEGORIES[-1],
    )
    return {
        "us_aqi": int(us_aqi),
        "aqi_standard": AQI_STANDARD,
        "aqi_label": AQI_STANDARD_LABEL,
        "aqi_standard_note": AQI_STANDARD_NOTE,
        "category": band["category"],
        "color": band["color"],
        "risk_level": band["risk_level"],
        "interpretation": band["interpretation"],
    }


def identify_dominant_pollutant(pollutants: Dict[str, Optional[float]]) -> Dict[str, Any]:
    """
    Identify the most concerning available pollutant by comparing normalized ratio
    against US reference levels. Never invents values for missing pollutants.
    """
    scored: List[Tuple[str, float, float]] = []
    for key, meta in POLLUTANT_METADATA.items():
        val = pollutants.get(key)
        if val is not None:
            ratio = float(val) / float(meta["reference_threshold"])
            scored.append((key, float(val), ratio))

    if not scored:
        return {
            "key": None,
            "label": "Unavailable",
            "value": None,
            "unit": "",
            "ratio_to_reference": None,
            "explanation": "No pollutant concentrations were available to determine a dominant pollutant.",
        }

    scored.sort(key=lambda item: item[2], reverse=True)
    dom_key, dom_val, dom_ratio = scored[0]
    meta = POLLUTANT_METADATA[dom_key]
    return {
        "key": dom_key,
        "label": meta["label"],
        "full_name": meta["full_name"],
        "value": dom_val,
        "unit": meta["unit"],
        "ratio_to_reference": round(dom_ratio, 2),
        "explanation": (
            f"{meta['label']} ({dom_val} {meta['unit']}) is currently the highest relative contributor "
            f"among measured pollutants ({round(dom_ratio * 100)}% of its reference level of "
            f"{meta['reference_threshold']} {meta['unit']}). {meta['summary']}"
        ),
        "precautions": meta["precautions"],
    }


def format_pollutant_cards(pollutants: Dict[str, Optional[float]]) -> List[Dict[str, Any]]:
    """Format pollutant concentrations with metadata and explicit missing-data handling."""
    cards: List[Dict[str, Any]] = []
    for key, meta in POLLUTANT_METADATA.items():
        val = pollutants.get(key)
        cards.append(
            {
                "key": key,
                "label": meta["label"],
                "full_name": meta["full_name"],
                "value": val,
                "display_value": f"{val} {meta['unit']}" if val is not None else "Not available",
                "unit": meta["unit"],
                "available": val is not None,
                "summary": meta["summary"],
                "sources": meta["sources"],
                "precautions": meta["precautions"],
                "provenance": "Live model data (Open-Meteo)",
            }
        )
    return cards


def compute_city_environmental_score(
    us_aqi: Optional[int], pollutants: Dict[str, Optional[float]]
) -> Dict[str, Any]:
    """
    Compute a transparent composite City Environmental Score (0-100, higher = cleaner).
    Missing indicators are omitted and remaining weights are re-normalized.
    Explicitly NOT an official government rating.
    """
    components: List[Tuple[str, float, float]] = []

    aqi_sub = _normalize_sub_score(us_aqi, SCORE_CAPS["us_aqi"])
    if aqi_sub is not None:
        components.append(("US AQI", SCORE_WEIGHTS["us_aqi"], round(aqi_sub, 1)))

    pm25_sub = _normalize_sub_score(pollutants.get("pm2_5"), SCORE_CAPS["pm2_5"])
    if pm25_sub is not None:
        components.append(("PM2.5", SCORE_WEIGHTS["pm2_5"], round(pm25_sub, 1)))

    pm10_sub = _normalize_sub_score(pollutants.get("pm10"), SCORE_CAPS["pm10"])
    if pm10_sub is not None:
        components.append(("PM10", SCORE_WEIGHTS["pm10"], round(pm10_sub, 1)))

    gas_scores = [
        score
        for score in (
            _normalize_sub_score(pollutants.get("nitrogen_dioxide"), SCORE_CAPS["nitrogen_dioxide"]),
            _normalize_sub_score(pollutants.get("ozone"), SCORE_CAPS["ozone"]),
        )
        if score is not None
    ]
    if gas_scores:
        components.append(("NO₂/O₃", SCORE_WEIGHTS["gases"], round(sum(gas_scores) / len(gas_scores), 1)))

    if not components:
        return {
            "score": None,
            "grade": "Unavailable",
            "components": [],
            "methodology": "Insufficient environmental indicators available to compute score.",
            "disclaimer": "Computed by Nirikshan (rule-based). Not an official government rating.",
        }

    total_weight = sum(w for _, w, _ in components)
    score = int(round(sum((w / total_weight) * sub for _, w, sub in components)))

    if score >= 80:
        grade = "Clean"
    elif score >= 60:
        grade = "Fair"
    elif score >= 40:
        grade = "Moderate Stress"
    else:
        grade = "High Stress"

    return {
        "score": score,
        "grade": grade,
        "components": [
            {"indicator": name, "base_weight": w, "normalized_weight": round(w / total_weight, 2), "sub_score": sub}
            for name, w, sub in components
        ],
        "methodology": (
            "Weighted composite of US AQI (50%), PM2.5 (25%), PM10 (15%), and NO₂/O₃ (10%), "
            "normalized 0–100 with missing indicators excluded by re-normalizing remaining weights."
        ),
        "disclaimer": "Computed by Nirikshan (rule-based). Not an official government rating.",
    }
