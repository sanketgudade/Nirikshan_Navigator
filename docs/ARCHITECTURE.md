# Architecture — Nirikshan Navigator

## Overview
Nirikshan Navigator follows a layered Flask architecture separating HTTP routing, domain services, data persistence, and vanilla JS presentation.

## Backend Layers
1. **Routes (`backend/routes/`)**: Request parsing, coordinate/input validation, HTTP status codes, and standardized JSON envelopes (`{ok, data, error, meta}`).
2. **Services (`backend/services/`)**:
   - `open_meteo_service.py` & `geocoding_service.py`: External HTTP integration with TTL caching and timeouts.
   - `aqi_service.py`: US EPA AQI categorization, PM sub-index fallback calculation, dominant pollutant ranking, and City Environmental Score.
   - `forecast_service.py`: 24h/4-day outlook, Smart Outdoor Activity Planner, statistical Spike Detector, and descriptive weather relationship.
   - `recommendation_service.py`: US EPA risk levels (`LOW`/`MODERATE`/`HIGH`) and data-driven Daily Air Action Plan.
   - `gemini_service.py` & `fallback_service.py`: Hybrid AI layer with `google-genai` JSON validation and deterministic rules.
   - `exposure_service.py`, `commute_service.py`, `indoor_service.py`, `sustainability_service.py`: Specialized citizen intelligence modules.
3. **Persistence (`backend/models/database.py` & `database/schema.sql`)**:
   - Default SQLite database (`database/nirikshan.db`) initialized automatically on app startup.
   - Uses standard SQL DDL/DML so migrating to MySQL requires only swapping the connection/placeholder driver and configuring `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` via `.env` (never committed to Git).

## City Environmental Score Methodology
- Indicators & base weights: US AQI (50%), PM2.5 (25%), PM10 (15%), NO₂/O₃ average (10%).
- Sub-scores are linearly normalized to `0–100` (higher = cleaner air).
- If an indicator is missing (`null`), it is excluded and remaining weights are re-normalized rather than substituting zeros.
- Explicitly labelled as a Nirikshan rule-based composite index, not an official government rating.
