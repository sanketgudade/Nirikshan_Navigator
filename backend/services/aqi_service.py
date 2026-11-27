"""US EPA AQI classification, sub-index fallback calculation, dominant pollutant, and City Environmental Score."""

from typing import Dict, List, Optional, Tuple
from backend.utils.constants import (
    AQI_STANDARD,
    AQI_STANDARD_LABEL,
    AQI_STANDARD_NOTE,
    PM10_BREAKPOINTS,
    PM25_BREAKPOINTS,
    POLLUTANT_METADATA,
    US_EPA_CATEGORIES,
)


def _linear_aqi(conc: float, breakpoints: list) -> Optional[int]:
    """Compute US EPA linear sub-index from concentration breakpoints."""
    if conc is None or conc < 0:
        return None
    for c_low, c_high, i_low, i_high in breakpoints:
        if c_low <= conc <= c_high:
            return int(round(((i_high - i_low) / (c_high - c_low)) * (conc - c_low) + i_low))
    if conc > breakpoints[-1][1]:
        return 500
    return None


def calculate_us_aqi_from_pm(pm2_5: Optional[float], pm10: Optional[float]) -> Optional[int]:
    """Fallback US EPA AQI calculation using PM2.5 / PM10 if Open-Meteo us_aqi is missing."""
    candidates = []
    if pm2_5 is not None:
        val = _linear_aqi(round(float(pm2_5), 1), PM25_BREAKPOINTS)
        if val is not None:
            candidates.append(val)
    if pm10 is not None:
        val = _linear_aqi(round(float(pm10), 0), PM10_BREAKPOINTS)
        if val is not None:
            candidates.append(val)
    return max(candidates) if candidates else None


def classify_us_aqi(us_aqi: Optional[int]) -> Dict:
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

    for band in US_EPA_CATEGORIES:
        if band["min"] <= us_aqi <= band["max"]:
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

    # Above 500 -> Hazardous
    top = US_EPA_CATEGORIES[-1]
    return {
        "us_aqi": int(us_aqi),
        "aqi_standard": AQI_STANDARD,
        "aqi_label": AQI_STANDARD_LABEL,
        "aqi_standard_note": AQI_STANDARD_NOTE,
        "category": top["category"],
        "color": top["color"],
        "risk_level": top["risk_level"],
        "interpretation": top["interpretation"],
    }


def identify_dominant_pollutant(pollutants: Dict[str, Optional[float]]) -> Dict:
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


def format_pollutant_cards(pollutants: Dict[str, Optional[float]]) -> List[Dict]:
    """Format pollutant concentrations with metadata and explicit missing-data handling."""
    cards = []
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


def compute_city_environmental_score(us_aqi: Optional[int], pollutants: Dict[str, Optional[float]]) -> Dict:
    """
    Transparent composite City Environmental Score (0-100, higher = cleaner).
    Weights: US AQI (50%), PM2.5 (25%), PM10 (15%), NO2+O3 average (10%).
    Missing indicators are omitted and remaining weights are re-normalized.
    Explicitly NOT an official government rating.
    """
    components = []

    if us_aqi is not None:
        aqi_sub = max(0.0, min(100.0, 100.0 - (us_aqi / 3.0)))
        components.append(("US AQI", 0.50, round(aqi_sub, 1)))

    if pollutants.get("pm2_5") is not None:
        pm25_sub = max(0.0, min(100.0, 100.0 - (pollutants["pm2_5"] / 150.0) * 100.0))
        components.append(("PM2.5", 0.25, round(pm25_sub, 1)))

    if pollutants.get("pm10") is not None:
        pm10_sub = max(0.0, min(100.0, 100.0 - (pollutants["pm10"] / 250.0) * 100.0))
        components.append(("PM10", 0.15, round(pm10_sub, 1)))

    gas_scores = []
    if pollutants.get("nitrogen_dioxide") is not None:
        gas_scores.append(max(0.0, min(100.0, 100.0 - (pollutants["nitrogen_dioxide"] / 200.0) * 100.0)))
    if pollutants.get("ozone") is not None:
        gas_scores.append(max(0.0, min(100.0, 100.0 - (pollutants["ozone"] / 240.0) * 100.0)))
    if gas_scores:
        components.append(("NO₂/O₃", 0.10, round(sum(gas_scores) / len(gas_scores), 1)))

    if not components:
        return {
            "score": None,
            "grade": "Unavailable",
            "components": [],
            "methodology": "Insufficient environmental indicators available to compute score.",
            "disclaimer": "Computed by Nirikshan (rule-based). Not an official government rating.",
        }

    total_weight = sum(w for _, w, _ in components)
    weighted_score = sum((w / total_weight) * sub for _, w, sub in components)
    score = int(round(weighted_score))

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
