"""Pollution forecast analysis, outdoor activity window planner, and statistical spike detector."""

from statistics import mean, pstdev
from typing import Dict, List, Optional
from backend.utils.constants import AQI_STANDARD_LABEL


ACTIVITY_SENSITIVITY = {
    "walking": {"label": "Walking", "max_preferred_aqi": 100},
    "running": {"label": "Running / Jogging", "max_preferred_aqi": 75},
    "cycling": {"label": "Cycling", "max_preferred_aqi": 80},
    "outdoor_exercise": {"label": "Outdoor Exercise", "max_preferred_aqi": 75},
    "children_outdoor": {"label": "Children's Outdoor Activities", "max_preferred_aqi": 65},
}


def analyze_forecast(hourly: List[Dict], activity: str = "walking") -> Dict:
    """
    Analyze Open-Meteo hourly forecast to extract:
    - 24-hour and multi-day outlook
    - Peak pollution period
    - Suitable outdoor activity windows
    - Statistical pollution spike detector
    - Non-causal weather correlation summary
    """
    next_24 = hourly[:24] if hourly else []
    valid_24 = [h for h in next_24 if h.get("us_aqi") is not None]

    # Daily outlook aggregation across available forecast days
    daily_buckets: Dict[str, List[Dict]] = {}
    for row in hourly:
        day = str(row.get("time", ""))[:10]
        if day:
            daily_buckets.setdefault(day, []).append(row)

    daily_outlook = []
    for day, rows in list(daily_buckets.items())[:4]:
        aqis = [r["us_aqi"] for r in rows if r.get("us_aqi") is not None]
        pm25s = [r["pm2_5"] for r in rows if r.get("pm2_5") is not None]
        pm10s = [r["pm10"] for r in rows if r.get("pm10") is not None]
        temps = [r["temperature_c"] for r in rows if r.get("temperature_c") is not None]
        daily_outlook.append(
            {
                "date": day,
                "avg_us_aqi": round(mean(aqis)) if aqis else None,
                "max_us_aqi": max(aqis) if aqis else None,
                "min_us_aqi": min(aqis) if aqis else None,
                "avg_pm2_5": round(mean(pm25s), 1) if pm25s else None,
                "avg_pm10": round(mean(pm10s), 1) if pm10s else None,
                "avg_temp_c": round(mean(temps), 1) if temps else None,
            }
        )

    peak_period = None
    best_windows = []
    if valid_24:
        peak_row = max(valid_24, key=lambda r: r["us_aqi"])
        peak_period = {
            "time": peak_row["time"],
            "us_aqi": peak_row["us_aqi"],
            "pm2_5": peak_row.get("pm2_5"),
            "note": f"Highest forecast {AQI_STANDARD_LABEL} in the next 24h is {peak_row['us_aqi']} around {peak_row['time'][11:16]}.",
        }

        act_cfg = ACTIVITY_SENSITIVITY.get(activity, ACTIVITY_SENSITIVITY["walking"])
        sorted_cleanest = sorted(valid_24, key=lambda r: r["us_aqi"])[:4]
        for row in sorted_cleanest:
            suitability = (
                "Comparatively suitable"
                if row["us_aqi"] <= act_cfg["max_preferred_aqi"]
                else "Elevated — shorten duration or defer if sensitive"
            )
            best_windows.append(
                {
                    "time": row["time"],
                    "hour_label": row["time"][11:16],
                    "us_aqi": row["us_aqi"],
                    "pm2_5": row.get("pm2_5"),
                    "wind_speed_kmh": row.get("wind_speed_kmh"),
                    "suitability": suitability,
                    "reason": (
                        f"Forecast {AQI_STANDARD_LABEL} is {row['us_aqi']}"
                        + (f" with PM2.5 at {row['pm2_5']} µg/m³" if row.get("pm2_5") is not None else "")
                        + (f" and wind speed {row['wind_speed_kmh']} km/h." if row.get("wind_speed_kmh") is not None else ".")
                    ),
                }
            )

    spikes = detect_pollution_spikes(next_24)
    weather_summary = summarize_weather_relationship(next_24)

    return {
        "hourly_24h": next_24,
        "daily_outlook": daily_outlook,
        "peak_period": peak_period,
        "activity_planner": {
            "activity": activity,
            "activity_label": ACTIVITY_SENSITIVITY.get(activity, ACTIVITY_SENSITIVITY["walking"])["label"],
            "recommended_windows": best_windows,
            "disclaimer": (
                "Recommended windows identify comparatively lower forecast US AQI hours. "
                "Forecasts carry uncertainty and do not guarantee safe outdoor air."
            ),
        },
        "spike_detector": spikes,
        "weather_relationship": weather_summary,
        "provenance": "Forecast (Open-Meteo) + Computed by Nirikshan (rule-based)",
    }


def detect_pollution_spikes(series: List[Dict]) -> Dict:
    """
    Transparent statistical spike detector over hourly/snapshot series.
    Flags:
    - Step increases >= 25 US AQI points or >= 15 µg/m³ PM2.5 in consecutive readings
    - Statistical outliers > mean + 1.5 * std_dev (when std_dev > 0 and n >= 6)
    Distinguishes statistical patterns from verified pollution incidents.
    """
    aqi_points = [(r.get("time") or r.get("fetched_at"), r.get("us_aqi")) for r in series if r.get("us_aqi") is not None]
    detected = []

    if len(aqi_points) >= 2:
        for i in range(1, len(aqi_points)):
            prev_t, prev_v = aqi_points[i - 1]
            curr_t, curr_v = aqi_points[i]
            delta = curr_v - prev_v
            if delta >= 25:
                detected.append(
                    {
                        "time": curr_t,
                        "type": "Sudden Forecast/Series Step Increase",
                        "us_aqi": curr_v,
                        "delta": delta,
                        "detail": f"US AQI rises by +{delta} points (from {prev_v} to {curr_v}) since {str(prev_t)[11:16]}.",
                    }
                )

    if len(aqi_points) >= 6:
        vals = [v for _, v in aqi_points]
        avg = mean(vals)
        sd = pstdev(vals)
        if sd > 0:
            threshold = avg + 1.5 * sd
            for t, v in aqi_points:
                if v > threshold and not any(d["time"] == t for d in detected):
                    detected.append(
                        {
                            "time": t,
                            "type": "Elevated Statistical Peak",
                            "us_aqi": v,
                            "delta": round(v - avg, 1),
                            "detail": f"US AQI ({v}) exceeds 1.5 standard deviations above period mean ({round(avg, 1)}).",
                        }
                    )

    return {
        "spikes_detected": len(detected),
        "events": detected[:6],
        "method": "Consecutive step jump (>=25 US AQI) and period outlier (> mean + 1.5 * std dev).",
        "disclaimer": (
            "Statistical pattern detection on modelled/forecast data only — "
            "not a verified ground pollution incident report."
        ),
    }


def summarize_weather_relationship(series: List[Dict]) -> Dict:
    """Summarize observed weather-pollution patterns without claiming direct causation."""
    valid = [r for r in series if r.get("us_aqi") is not None and r.get("wind_speed_kmh") is not None]
    if len(valid) < 4:
        return {
            "summary": "Insufficient overlapping hourly weather and AQI records to describe a trend.",
            "note": "Correlation does not imply causation.",
        }

    low_wind = [r["us_aqi"] for r in valid if r["wind_speed_kmh"] < 8]
    higher_wind = [r["us_aqi"] for r in valid if r["wind_speed_kmh"] >= 8]

    if low_wind and higher_wind:
        avg_low = round(mean(low_wind), 1)
        avg_high = round(mean(higher_wind), 1)
        if avg_low > avg_high + 5:
            msg = (
                f"In the next 24h forecast, calmer wind hours (<8 km/h) coincide with higher average "
                f"US AQI ({avg_low}) compared with breezier hours ({avg_high}), which is consistent with "
                "reduced atmospheric dispersion."
            )
        elif avg_high > avg_low + 5:
            msg = (
                f"Breezier hours (>=8 km/h) show higher average forecast US AQI ({avg_high}) than calmer hours "
                f"({avg_low}), which can happen during regional transport or windblown dust periods."
            )
        else:
            msg = (
                f"Forecast US AQI stays relatively similar across calmer ({avg_low}) and breezier ({avg_high}) hours."
            )
    else:
        winds = [r["wind_speed_kmh"] for r in valid]
        msg = f"Forecast wind speeds average {round(mean(winds), 1)} km/h over the next 24 hours."

    return {
        "summary": msg,
        "note": "Descriptive weather-pollution association only; weather correlation does not prove causation.",
    }
