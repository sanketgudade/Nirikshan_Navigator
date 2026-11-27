# REST API Documentation

All endpoints return:
```json
{
  "ok": true,
  "data": {},
  "error": null,
  "meta": {
    "source": "open-meteo",
    "provenance": "Live model data (Open-Meteo)",
    "timestamp": "2026-11-27T14:30:00Z",
    "aqi_standard": "US_EPA"
  }
}
```

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Liveness, SQLite health, and Gemini configuration status |
| `GET` | `/api/dashboard?latitude=&longitude=&city=` | Bundled AQI, pollutants, weather, score, insights, daily plan |
| `GET` | `/api/air-quality?latitude=&longitude=` | Normalized Open-Meteo current air quality & weather |
| `GET` | `/api/geocode?city=` | Open-Meteo location search |
| `GET` | `/api/forecast?latitude=&longitude=&activity=` | Hourly/daily outlook, activity windows, spike detector |
| `POST` | `/api/assistant/chat` | Context-aware Nirikshan AI chat (`{message, latitude, longitude, city}`) |
| `GET/DELETE` | `/api/assistant/history` | Retrieve or clear chat history |
| `POST` | `/api/recommendations` | Health guidance + Daily Air Action Plan |
| `POST` | `/api/health/analyze` | Profile-specific risk level (`LOW`/`MODERATE`/`HIGH`) |
| `POST` | `/api/exposure/analyze` | PM2.5 (`µg/m³`) × duration (`hours`) relative indicator |
| `POST` | `/api/commute/compare` | CleanRoute Haversine + grid AQ + UK DEFRA CO₂ comparison |
| `POST` | `/api/indoor/analyze` | Rule-based indoor air advisory |
| `POST` | `/api/sustainability/calculate` | UK DEFRA 2023 CO₂ savings calculator & logger |
| `GET` | `/api/sustainability/summary` | Weekly/monthly totals and eco-challenges |
| `POST` | `/api/sustainability/challenges/<code>/toggle` | Toggle eco-challenge completion |
| `GET` | `/api/analytics/history?latitude=&longitude=&days=7` | Stored SQLite snapshots + spike analysis |
| `POST` | `/api/cities/compare` | Side-by-side comparison for 2–5 cities |
| `GET/POST/DELETE` | `/api/cities/saved` | Manage saved favorite cities |
| `GET/POST/DELETE` | `/api/alerts` | Manage threshold alert rules (`us_aqi`, `pm2_5`, `pm10`) |
| `GET/POST` | `/api/preferences` | Guest profile theme, default city, and health category |
