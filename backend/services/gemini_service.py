"""Google Gemini AI integration using the google-genai SDK with strict schema validation and fallback."""

import hashlib
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from typing import Dict
from backend.models.database import get_daily_usage, increment_daily_usage
from backend.services.fallback_service import generate_fallback_response
from backend.utils.constants import AQI_STANDARD, AQI_STANDARD_NOTE

logger = logging.getLogger(__name__)

VALID_RISK_LEVELS = {"low", "moderate", "high", "unknown"}
VALID_CONFIDENCE = {"high", "moderate", "low"}


def _build_prompt(question: str, context: Dict) -> str:
    """Build structured, safety-bounded prompt for Gemini JSON output."""
    safe_context = {
        "city": context.get("city"),
        "coordinates": context.get("coordinates"),
        "aqi_standard": AQI_STANDARD,
        "us_aqi": context.get("us_aqi"),
        "aqi_category": context.get("aqi_category"),
        "pollutants_ug_m3": context.get("pollutants"),
        "dominant_pollutant": context.get("dominant_pollutant"),
        "weather": context.get("weather"),
        "best_activity_window": context.get("best_activity_window"),
        "peak_period": context.get("peak_period"),
        "user_health_category": context.get("health_category", "general_adult"),
        "activity_type": context.get("activity_type", "general"),
    }
    return (
        "You are Nirikshan AI, an urban air-quality intelligence assistant. "
        "Answer the user's question strictly using the supplied JSON environmental context.\n\n"
        "STRICT RULES:\n"
        "1. NEVER invent or extrapolate AQI or pollutant numbers not present in the context.\n"
        "2. All AQI values use US_EPA standard ('US AQI'). Never reinterpret them as CPCB (India) AQI.\n"
        "3. Never provide medical diagnosis or claim any mask or action eliminates pollution exposure.\n"
        "4. Never output numeric confidence percentages; use qualitative confidence: 'high', 'moderate', or 'low'.\n"
        "5. Return ONLY a valid JSON object matching this exact schema:\n"
        "{\n"
        '  "direct_answer": "string",\n'
        '  "summary": "string",\n'
        '  "risk_level": "low | moderate | high | unknown",\n'
        '  "dominant_pollutant": "string",\n'
        '  "pollutant_explanation": "string",\n'
        '  "recommendations": ["string", "..."],\n'
        '  "suggested_action": "string",\n'
        '  "best_activity_window": "string or null",\n'
        '  "reasoning": "string",\n'
        '  "data_used": ["string", "..."],\n'
        '  "confidence": "high | moderate | low",\n'
        '  "confidence_reason": "string",\n'
        '  "limitations": ["string", "..."]\n'
        "}\n\n"
        f"CONTEXT JSON:\n{json.dumps(safe_context)}\n\n"
        f"USER QUESTION:\n{question}"
    )


def _validate_ai_json(raw_text: str, context: Dict) -> Dict:
    """Parse and validate Gemini JSON response; raise ValueError if malformed."""
    if not raw_text or not isinstance(raw_text, str):
        raise ValueError("Empty response text from Gemini.")

    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()

    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Gemini output is not a JSON object.")

    required_strings = [
        "direct_answer",
        "summary",
        "dominant_pollutant",
        "pollutant_explanation",
        "suggested_action",
        "reasoning",
        "confidence_reason",
    ]
    for field in required_strings:
        if not isinstance(parsed.get(field), str) or not parsed[field].strip():
            raise ValueError(f"Missing or invalid string field: {field}")

    risk = str(parsed.get("risk_level", "")).lower().strip()
    if risk not in VALID_RISK_LEVELS:
        raise ValueError("Invalid risk_level")

    conf = str(parsed.get("confidence", "")).lower().strip()
    if conf not in VALID_CONFIDENCE:
        raise ValueError("Invalid qualitative confidence")

    recs = parsed.get("recommendations")
    if not isinstance(recs, list) or not all(isinstance(r, str) and r.strip() for r in recs):
        raise ValueError("Invalid recommendations list")

    data_used = parsed.get("data_used")
    if not isinstance(data_used, list):
        data_used = []

    limitations = parsed.get("limitations")
    if not isinstance(limitations, list):
        limitations = []
    if AQI_STANDARD_NOTE not in limitations:
        limitations.append(AQI_STANDARD_NOTE)

    best_win = parsed.get("best_activity_window")
    if best_win is not None and not isinstance(best_win, str):
        best_win = str(best_win)

    return {
        "direct_answer": parsed["direct_answer"].strip(),
        "summary": parsed["summary"].strip(),
        "risk_level": risk,
        "dominant_pollutant": parsed["dominant_pollutant"].strip(),
        "pollutant_explanation": parsed["pollutant_explanation"].strip(),
        "recommendations": [r.strip() for r in recs[:5]],
        "suggested_action": parsed["suggested_action"].strip(),
        "best_activity_window": best_win,
        "reasoning": parsed["reasoning"].strip(),
        "data_used": [str(d).strip() for d in data_used[:6]],
        "confidence": conf,
        "confidence_reason": parsed["confidence_reason"].strip(),
        "limitations": [str(l).strip() for l in limitations[:5]],
        "used_fallback": False,
        "assistant_mode": "Google Gemini (gemini-2.0-flash)",
    }


def _invoke_gemini_model(prompt: str, api_key: str, model_name: str, timeout_seconds: int) -> str:
    """Execute the Google Gen AI request under a hard thread-pool timeout."""
    from google import genai  # Currently supported Google Gen AI Python SDK

    def _invoke() -> str:
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        return getattr(resp, "text", "") or ""

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(_invoke)
        return future.result(timeout=timeout_seconds)


def ask_nirikshan_ai(
    question: str,
    context: Dict,
    api_key: str,
    model_name: str = "gemini-2.0-flash",
    timeout_seconds: int = 10,
    daily_cap: int = 200,
    db_path: str = "",
) -> Dict:
    """
    Query Gemini using google-genai SDK with timeout, daily cap, schema validation,
    and deterministic fallback. Logs only prompt SHA-256 hash, latency, and fallback flag.
    """
    prompt = _build_prompt(question, context)
    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]
    start = time.monotonic()

    if not api_key:
        result = generate_fallback_response(question, context)
        logger.info("AI call prompt_hash=%s latency_ms=0 used_fallback=True reason=no_key", prompt_hash)
        return result

    if db_path and get_daily_usage(db_path, "gemini") >= daily_cap:
        result = generate_fallback_response(question, context)
        result["limitations"].append("Daily Gemini API cap reached; deterministic fallback used.")
        logger.info("AI call prompt_hash=%s latency_ms=0 used_fallback=True reason=daily_cap", prompt_hash)
        return result

    try:
        raw_text = _invoke_gemini_model(prompt, api_key, model_name, timeout_seconds)

        if db_path:
            increment_daily_usage(db_path, "gemini")

        validated = _validate_ai_json(raw_text, context)
        latency_ms = int((time.monotonic() - start) * 1000)
        logger.info(
            "AI call prompt_hash=%s latency_ms=%d used_fallback=False",
            prompt_hash,
            latency_ms,
        )
        return validated

    except FutureTimeout:
        latency_ms = int((time.monotonic() - start) * 1000)
        logger.warning(
            "AI call timeout prompt_hash=%s latency_ms=%d used_fallback=True",
            prompt_hash,
            latency_ms,
        )
        result = generate_fallback_response(question, context)
        result["limitations"].append("Gemini request timed out; deterministic fallback used.")
        return result
    except Exception as exc:
        latency_ms = int((time.monotonic() - start) * 1000)
        logger.warning(
            "AI call fallback prompt_hash=%s latency_ms=%d used_fallback=True err=%s",
            prompt_hash,
            latency_ms,
            type(exc).__name__,
        )
        result = generate_fallback_response(question, context)
        return result
