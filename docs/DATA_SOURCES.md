# Data Sources & Methodology

## 1. Environmental APIs (Open-Meteo)
- **Air Quality API**: `https://air-quality-api.open-meteo.com/v1/air-quality` — provides `us_aqi`, `pm2_5`, `pm10`, `carbon_monoxide`, `nitrogen_dioxide`, `sulphur_dioxide`, and `ozone` at ~11 km atmospheric model resolution.
- **Weather Forecast API**: `https://api.open-meteo.com/v1/forecast` — provides temperature (`temperature_2m`), relative humidity (`relative_humidity_2m`), and wind speed (`wind_speed_10m`).
- **Geocoding API**: `https://geocoding-api.open-meteo.com/v1/search` — resolves city/place names to WGS84 coordinates.

## 2. AQI Standard Disclosure
- All AQI values shown in Nirikshan Navigator follow **US EPA AQI (`US_EPA`)**.
- Indian CPCB AQI is **not** provided by Open-Meteo and is never mixed into US EPA thresholds.

## 3. Carbon Emission Factors (UK DEFRA 2023)
- Petrol car (average baseline): `192 g CO₂/km`
- Carpool (2 occupants, derived): `96 g CO₂/km`
- Public bus (average occupancy): `82 g CO₂/km`
- Metro / rail: `41 g CO₂/km`
- Cycling / Walking: `0 g CO₂/km`
- Savings formula: `(192 - chosen_mode_factor) × distance_km`.

## 4. Exposure Indicator Formula
- `Exposure Indicator = PM2.5 (µg/m³) × Duration (hours)`
- Strictly a relative comparison metric; refuses computation when PM2.5 is missing.
