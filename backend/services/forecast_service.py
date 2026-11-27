"""Pollution forecast analysis, outdoor activity window planner, and statistical spike detector."""

from statistics import mean, pstdev
from typing import Any, Dict, List, Optional
from backend.utils.constants import AQI_STANDARD_LABEL

FORECAST_HOURS_WINDOW = 24
MAX_OUTLOOK_DAYS = 4
MAX_ACTIVITY_WINDOWS = 4
SPIKE_STEP_AQI_DELTA = 25
SPIKE_STD_MULTIPLIER = 1.5
MIN_OUTLIER_POINTS = 6
MAX_REPORTED_SPIKES = 6
CALM_WIND_THRESHOLD_KMH = 8.0
WIND_AQI_DIFF_THRESHOLD = 5.0

ACTIVITY_SENSITIVITY: Dict[str, Dict[str, Any]] = {
    "walking": {"label": "Walking", "max_preferred_aqi": 100},
    "running": {"label": "Running / Jogging", "max_preferred_aqi": 75},
    "cycling": {"label": "Cycling", "max_preferred_aqi": 80},
    "outdoor_exercise": {"label": "Outdoor Exercise", "max_preferred_aqi": 75},
    "children_outdoor": {"label": "Children's Outdoor Activities", "max_preferred_aqi": 65},
}


def _safe_mean(values: List[float], digits: Optional[int] = 1) -> Optional[float]:
    """Return rounded arithmetic mean for a non-empty list, or None."""
    if not values:
        return None
    avg = mean(values)
    return round(avg) if digits is None else round(avg, digits)


def _build_daily_outlook(hourly: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Aggregate hourly forecast records into multi-day summaries."""
    daily_buckets: Dict[str, List[Dict[str, Any]]] = {}
    for row in hourly:
        day = str(row.get("time", ""))[:10]
        if day:
            daily_buckets.setdefault(day, []).append(row)

    outlook: List[Dict[str, Any]] = []
    for day, rows in list(daily_buckets.items())[:MAX_OUTLOOK_DAYS]:
        aqis = [r["us_aqi"] for r in rows if r.get("us_aqi") is not None]
        pm25s = [r["pm2_5"] for r in rows if r.get("pm2_5") is not None]
        pm10s = [r["pm10"] for r in rows if r.get("pm10") is not None]
        temps = [r["temperature_c"] for r in rows if r.get("temperature_c") is not None]
        outlook.append(
            {
                "date": day,
                "avg_us_aqi": _safe_mean(aqis, digits=None),
                "max_us_aqi": max(aqis) if aqis else None,
                "min_us_aqi": min(aqis) if aqis else None,
                "avg_pm2_5": _safe_mean(pm25s, digits=1),
                "avg_pm10": _safe_mean(pm10s, digits=1),
                "avg_temp_c": _safe_mean(temps, digits=1),
            }
        )
    return outlook


def _select_outdoor_windows(
    valid_24: List[Dict[str, Any]], activity: str
) -> tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    """Identify the 24h peak pollution period and cleanest outdoor activity windows."""
    if not valid_24:
        return None, []

    peak_row = max(valid_24, key=lambda r: r["us_aqi"])
    peak_period = {
        "time": peak_row["time"],
        "us_aqi": peak_row["us_aqi"],
        "pm2_5": peak_row.get("pm2_5"),
        "note": (
            f"Highest forecast {AQI_STANDARD_LABEL} in the next 24h is "
            f"{peak_row['us_aqi']} around {peak_row['time'][11:16]}."
        ),
    }

    act_cfg = ACTIVITY_SENSITIVITY.get(activity, ACTIVITY_SENSITIVITY["walking"])
    best_windows: List[Dict[str, Any]] = []
    for row in sorted(valid_24, key=lambda r: r["us_aqi"])[:MAX_ACTIVITY_WINDOWS]:
        suitability = (
            "Comparatively suitable"
            if row["us_aqi"] <= act_cfg["max_preferred_aqi"]
            else "Elevated — shorten duration or defer if sensitive"
        )
        pm_note = f" with PM2.5 at {row['pm2_5']} µg/m³" if row.get("pm2_5") is not None else ""
        wind_note = f" and wind speed {row['wind_speed_kmh']} km/h." if row.get("wind_speed_kmh") is not None else "."
        best_windows.append(
            {
                "time": row["time"],
                "hour_label": row["time"][11:16],
                "us_aqi": row["us_aqi"],
                "pm2_5": row.get("pm2_5"),
                "wind_speed_kmh": row.get("wind_speed_kmh"),
                "suitability": suitability,
                "reason": f"Forecast {AQI_STANDARD_LABEL} is {row['us_aqi']}{pm_note}{wind_note}",
            }
        )
    return peak_period, best_windows


def analyze_forecast(hourly: List[Dict[str, Any]], activity: str = "walking") -> Dict[str, Any]:
    """
    Analyze Open-Meteo hourly forecast to extract 24h/multi-day outlook, peak period,
    suitable outdoor activity windows, statistical spikes, and non-causal weather context.
    """
    next_24 = hourly[:FORECAST_HOURS_WINDOW] if hourly else []
    valid_24 = [h for h in next_24 if h.get("us_aqi") is not None]
    peak_period, best_windows = _select_outdoor_windows(valid_24, activity)
    act_label = ACTIVITY_SENSITIVITY.get(activity, ACTIVITY_SENSITIVITY["walking"])["label"]

    return {
        "hourly_24h": next_24,
        "daily_outlook": _build_daily_outlook(hourly),
        "peak_period": peak_period,
        "activity_planner": {
            "activity": activity,
            "activity_label": act_label,
            "recommended_windows": best_windows,
            "disclaimer": (
                "Recommended windows identify comparatively lower forecast US AQI hours. "
                "Forecasts carry uncertainty and do not guarantee safe outdoor air."
            ),
        },
        "spike_detector": detect_pollution_spikes(next_24),
        "weather_relationship": summarize_weather_relationship(next_24),
        "provenance": "Forecast (Open-Meteo) + Computed by Nirikshan (rule-based)",
    }


def detect_pollution_spikes(series: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Transparent statistical spike detector over hourly/snapshot series.
    Flags consecutive jumps >= 25 US AQI points and outliers > mean + 1.5 * std dev.
    """
    aqi_points = [
        (r.get("time") or r.get("fetched_at"), r.get("us_aqi"))
        for r in series
        if r.get("us_aqi") is not None
    ]
    detected: List[Dict[str, Any]] = []

    for i in range(1, len(aqi_points)):
        prev_t, prev_v = aqi_points[i - 1]
        curr_t, curr_v = aqi_points[i]
        delta = curr_v - prev_v
        if delta >= SPIKE_STEP_AQI_DELTA:
            detected.append(
                {
                    "time": curr_t,
                    "type": "Sudden Forecast/Series Step Increase",
                    "us_aqi": curr_v,
                    "delta": delta,
                    "detail": (
                        f"US AQI rises by +{delta} points (from {prev_v} to {curr_v}) "
                        f"since {str(prev_t)[11:16]}."
                    ),
                }
            )

    if len(aqi_points) >= MIN_OUTLIER_POINTS:
        vals = [v for _, v in aqi_points]
        avg = mean(vals)
        sd = pstdev(vals)
        if sd > 0:
            threshold = avg + SPIKE_STD_MULTIPLIER * sd
            seen_times = {d["time"] for d in detected}
            for ts, val in aqi_points:
                if val > threshold and ts not in seen_times:
                    detected.append(
                        {
                            "time": ts,
                            "type": "Elevated Statistical Peak",
                            "us_aqi": val,
                            "delta": round(val - avg, 1),
                            "detail": (
                                f"US AQI ({val}) exceeds {SPIKE_STD_MULTIPLIER} standard deviations "
                                f"above period mean ({round(avg, 1)})."
                            ),
                        }
                    )

    return {
        "spikes_detected": len(detected),
        "events": detected[:MAX_REPORTED_SPIKES],
        "method": (
            f"Consecutive step jump (>={SPIKE_STEP_AQI_DELTA} US AQI) and period outlier "
            f"(> mean + {SPIKE_STD_MULTIPLIER} * std dev)."
        ),
        "disclaimer": (
            "Statistical pattern detection on modelled/forecast data only — "
            "not a verified ground pollution incident report."
        ),
    }


def summarize_weather_relationship(series: List[Dict[str, Any]]) -> Dict[str, str]:
    """Summarize observed weather-pollution patterns without claiming direct causation."""
    valid = [
        r for r in series
        if r.get("us_aqi") is not None and r.get("wind_speed_kmh") is not None
    ]
    if len(valid) < 4:
        return {
            "summary": "Insufficient overlapping hourly weather and AQI records to describe a trend.",
            "note": "Correlation does not imply causation.",
        }

    low_wind = [r["us_aqi"] for r in valid if r["wind_speed_kmh"] < CALM_WIND_THRESHOLD_KMH]
    higher_wind = [r["us_aqi"] for r in valid if r["wind_speed_kmh"] >= CALM_WIND_THRESHOLD_KMH]

    if low_wind and higher_wind:
        avg_low = round(mean(low_wind), 1)
        avg_high = round(mean(higher_wind), 1)
        if avg_low > avg_high + WIND_AQI_DIFF_THRESHOLD:
            msg = (
                f"In the next 24h forecast, calmer wind hours (<{int(CALM_WIND_THRESHOLD_KMH)} km/h) coincide with "
                f"higher average US AQI ({avg_low}) compared with breezier hours ({avg_high}), consistent with "
                "reduced atmospheric dispersion."
            )
        elif avg_high > avg_low + WIND_AQI_DIFF_THRESHOLD:
            msg = (
                f"Breezier hours (>={int(CALM_WIND_THRESHOLD_KMH)} km/h) show higher average forecast US AQI "
                f"({avg_high}) than calmer hours ({avg_low}), which can happen during regional transport or windblown dust."
            )
        else:
            msg = f"Forecast US AQI stays relatively similar across calmer ({avg_low}) and breezier ({avg_high}) hours."
    else:
        winds = [r["wind_speed_kmh"] for r in valid]
        msg = f"Forecast wind speeds average {round(mean(winds), 1)} km/h over the next 24 hours."

    return {
        "summary": msg,
        "note": "Descriptive weather-pollution association only; weather correlation does not prove causation.",
    }
