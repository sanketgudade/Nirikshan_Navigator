# Testing Guide

## Automated Backend Suite (`pytest`)
All automated tests run offline using `unittest.mock.patch` and temporary SQLite databases via `tmp_path`:

```bash
pytest -v tests/
```

### Coverage Map (32 Tests across 6 Test Files)
- `tests/test_api.py`: Flask startup, `/api/health`, mocked Open-Meteo `/api/air-quality`, `/api/dashboard` (including active alert triggering), `/api/forecast`, `/api/commute/compare`, `/api/indoor/analyze`, `/api/sustainability/calculate`, `/api/cities/compare`, `429` AI rate limiting, `413` oversized payload limit, invalid/NaN coordinates, invalid city search, missing upstream payload, API timeout, security headers (CSP, Permissions-Policy), malformed JSON, 404 envelope.
- `tests/test_aqi.py`: US EPA AQI breakpoints, null preservation (`"Not available"`), City Environmental Score missing-data weight re-normalization, Pollution Spike Detector.
- `tests/test_assistant.py`: Mocked `google-genai` JSON validation, deterministic fallback without API key, malformed AI JSON fallback.
- `tests/test_recommendations.py`: LOW/MODERATE/HIGH health recommendations, Daily Air Action Plan, Indoor Air Guardian disclaimer, CleanRoute Haversine & grid disclaimer.
- `tests/test_exposure.py`: PM2.5 × duration exposure indicator, refusal when PM2.5 is missing, UK DEFRA 2023 CO₂ savings formula.
- `tests/test_database.py`: SQLite initialization, guest preferences, saved cities, snapshots, eco-challenges, sustainability actions, and alerts CRUD endpoints.

## Manual Frontend QA Checklist
1. **375px Mobile Layout**: Verify topbar wraps cleanly, mobile drawer opens/closes via menu button & Escape, and charts/tables do not overflow horizontally.
2. **Keyboard Navigation**: Tab through sidebar links, search bar, tooltip triggers, and form controls; press Enter to activate links/buttons.
3. **Reduced Motion**: Enable OS/browser `prefers-reduced-motion: reduce` and confirm skeleton shimmer and CSS transitions are disabled.
