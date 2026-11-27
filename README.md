# Nirikshan Navigator

> **"Inspect the Air. Navigate a Healthier Future."**  
> **Core Philosophy:** *"From Pollution Observation to Intelligent Environmental Action."*  
> **Category:** Artificial Intelligence · Environmental Technology · Smart Cities · Public Health · Sustainability · Data Analytics  
> **Event:** Hack2Skill – Challenge 6 Submission

---

## Table of Contents
1. [Project Overview](#1-project-overview)
2. [Problem Statement & Solution](#2-problem-statement--solution)
3. [10 Core Questions Answered](#3-10-core-questions-answered)
4. [Complete Modules & Competitive Features](#4-complete-modules--competitive-features)
5. [System Architecture & Diagrams](#5-system-architecture--diagrams)
6. [Database Entity-Relationship Diagram](#6-database-entity-relationship-diagram)
7. [Project Directory Structure](#7-project-directory-structure)
8. [Technology Stack](#8-technology-stack)
9. [Scientific Methodology & Transparency](#9-scientific-methodology--transparency)
10. [REST API Reference](#10-rest-api-reference)
11. [Installation & Local Setup](#11-installation--local-setup)
12. [Testing & Quality Assurance](#12-testing--quality-assurance)
13. [Live Demonstration Walkthrough](#13-live-demonstration-walkthrough)
14. [Deployment Guide (Render)](#14-deployment-guide-render)
15. [Security & Privacy Engineering](#15-security--privacy-engineering)
16. [Limitations, Non-Goals & Future Scope](#16-limitations-non-goals--future-scope)

---

## 1. Project Overview

**Nirikshan Navigator** is a full-stack, AI-powered urban air-quality and environmental intelligence platform built with **Python Flask**, **SQLite**, **HTML5/CSS3/Vanilla JavaScript**, **Chart.js**, **Leaflet.js**, **Open-Meteo APIs**, and the **Google Gen AI Python SDK (`google-genai`)**.

Unlike conventional AQI dashboards that display only raw numbers, Nirikshan Navigator combines atmospheric model data, transparent rule-based environmental analytics, and schema-validated generative AI to help citizens make practical daily decisions about outdoor exercise, personal exposure, indoor ventilation, urban commuting, and low-carbon mobility.

### Chosen Vertical, Target Persona, Approach & Assumptions
- **Chosen Vertical:** Hack2Skill **Challenge 6 – Urban Air Quality Assistant** (Environmental Technology, Public Health, Smart Cities & Sustainability).
- **Target Persona:** Urban citizens, daily commuters, joggers/exercisers, parents, older adults, and respiratory/cardiovascular-sensitive individuals needing clear, context-aware air-quality decisions.
- **Approach & Decision Logic:** Every user query and module first retrieves live modelled pollutants and hourly forecasts from Open-Meteo, enriches them with deterministic US EPA AQI classification, dominant-pollutant ratios, statistical spike rules, and UK DEFRA 2023 CO₂ factors, and then grounds **Google Gemini (`gemini-2.0-flash`)** in that verified JSON context (falling back to a deterministic rule engine whenever Gemini is unconfigured, timed out, or malformed).
- **Key Assumptions Made:**
  1. **AQI Standard:** Open-Meteo supplies `us_aqi` (US EPA AQI) and does not provide Indian CPCB AQI; all readings and thresholds strictly use **US EPA AQI**.
  2. **Spatial Resolution:** Open-Meteo atmospheric models operate at ~11 km grid resolution rather than street-level physical sensors; CleanRoute straight-line distances use the Haversine formula and typical urban speeds.
  3. **Exposure & Carbon Estimates:** Personal Exposure Indicator (`PM2.5 µg/m³ × hours`) is a relative comparison metric (not a clinical dose), and EcoImpact CO₂ savings use published UK DEFRA 2023 factors vs. a 192 g/km petrol car baseline.
  4. **Advisory Scope & Privacy:** All health and indoor guidance is informational (not medical advice), and guest mode persists preferences locally in SQLite without collecting personal PII.

---

## 2. Problem Statement & Solution

### The Problem
Urban residents routinely check air quality only to see an unexplained number. Existing AQI tools rarely clarify:
- Which specific pollutant is driving current air stress
- What a given AQI reading means for different sensitivity groups
- When outdoor exercise is comparatively less exposed across the day
- How to reduce personal exposure, manage indoor air, or compare commuting options
- How individual mobility choices translate into measurable carbon savings

### The Nirikshan Navigator Solution
Nirikshan Navigator implements a **hybrid environmental intelligence pipeline**:
1. **Retrieves real atmospheric and weather data** from Open-Meteo (Air Quality, Weather Forecast, and Geocoding APIs) without fabricating readings or monitoring stations.
2. **Applies deterministic domain intelligence** (US EPA AQI breakpoints, dominant pollutant ranking, statistical spike detection, UK DEFRA 2023 CO₂ factors, and PM2.5 exposure estimation).
3. **Grounds Google Gemini (`gemini-2.0-flash`)** in verified JSON context with strict output schema validation and an automatic **deterministic rule-based fallback** when no API key is configured, when quota is reached, or when upstream AI fails.

---

## 3. 10 Core Questions Answered

| # | Citizen Question | Platform Module Answering It |
|---|---|---|
| 1 | How polluted is the air around me? | **Overview Dashboard** (`/dashboard`) & **Pollution Map** (`/map`) |
| 2 | Which pollutants are contributing most? | **Dominant Pollutant & Pollutant Cards** (`PM2.5`, `PM10`, `O₃`, `NO₂`, `SO₂`, `CO`) |
| 3 | What does the current US AQI mean? | **US EPA AQI Gauge & AI Explanation** + **Pollution Awareness Mode** |
| 4 | Is it suitable to exercise outdoors? | **Health Intelligence** (`/health`) & **Nirikshan AI** (`/assistant`) |
| 5 | When could outdoor conditions be more suitable? | **Smart Outdoor Activity Planner** & **24h Forecast** (`/analytics`) |
| 6 | What precautions should I take? | **Personalized Health Advisory** (7 user categories, `LOW`/`MODERATE`/`HIGH`) |
| 7 | How can I improve my indoor environment? | **Indoor Air Guardian** (`/indoor`) |
| 8 | Can I choose a less pollution-exposed commute option? | **CleanRoute AI** (`/commute`) |
| 9 | How has my city's pollution changed? | **Pollution Analytics & Snapshot History** (`/analytics`) |
| 10 | What can I personally do for cleaner cities? | **EcoImpact Tracker & Eco-Challenges** (`/sustainability`) |

---

## 4. Complete Modules & Competitive Features

### Core Application Modules
1. **Intelligent US AQI Dashboard (`/dashboard`)**: Large US AQI readout with gauge marker, US EPA category badge, tooltip clarifying US EPA vs. CPCB AQI, 6 pollutant cards (`"Not available"` if null), weather strip, City Environmental Score, Daily Air Action Plan, and quick-action links.
2. **Smart Location Intelligence (Topbar + `/cities`)**: Open-Meteo Geocoding autocomplete search, permission-only browser geolocation, coordinates display, and SQLite favorite-city bookmarks.
3. **Nirikshan AI Assistant (`/assistant`)**: Conversational UI with activity/health context selectors, suggested prompts, typing indicator, copy/clear controls, SQLite chat history, Explainable AI sidebar, and deterministic fallback.
4. **Personalized Health Intelligence (`/health`)**: `LOW` / `MODERATE` / `HIGH` US EPA AQI guidance tailored to 7 profiles (`general_adult`, `child`, `older_adult`, `outdoor_worker`, `frequent_exerciser`, `respiratory_sensitive`, `cardiovascular_sensitive`) with non-medical disclaimer.
5. **Nirikshan Pollution Map (`/map`)**: Interactive Leaflet + OpenStreetMap viewer showing ~11 km grid circles and click-to-inspect grid points explicitly labelled as Open-Meteo modelled estimates.
6. **Pollution Forecast & Analytics (`/analytics`)**: Chart.js 24-hour US AQI & PM2.5 curve, pollutant bar comparison, temperature/wind chart, 4-day outlook table, and stored SQLite snapshot history.
7. **CleanRoute AI (`/commute`)**: Compares `Walking`, `Cycling`, `Metro / Rail`, `Public Bus`, `Carpool`, and `Solo Petrol Car` using Haversine straight-line distance, midpoint grid AQ, relative exposure, travel time, and UK DEFRA 2023 CO₂ savings.
8. **Indoor Air Guardian (`/indoor`)**: Advisory engine combining indoor conditions (ventilation, cooking, window status, smoke, dust, cleaning, filtration) with live outdoor US AQI.
9. **Personal Exposure Intelligence (`/health` → Exposure tab)**: Computes `Exposure Indicator = PM2.5 (µg/m³) × duration (hours)` and compares shorter-duration / lower-exertion schedules. Refuses computation if PM2.5 is unavailable.
10. **EcoImpact Tracker (`/sustainability`)**: Logs sustainable commutes, computes estimated CO₂ avoided via UK DEFRA 2023 factors, charts savings by mode, and tracks a 0–100 Weekly Sustainability Score.
11. **Multi-City Comparison (`/cities`)**: Compares 2–5 cities side by side on the unified US EPA AQI scale with Chart.js visualization.
12. **Smart Alerts (`/alerts`)**: Custom `us_aqi`, `pm2_5`, and `pm10` threshold rules evaluated on demand during data refreshes, with optional permission-based browser notifications.

### Competitive Differentiator Features
- **Smart Outdoor Activity Planner**: Evaluates 24-hour Open-Meteo forecasts to highlight comparatively lower-AQI windows for walking, running, cycling, general exercise, and children's play.
- **Pollution Spike Detector**: Flags `>= 25` US AQI consecutive step jumps and statistical outliers (`> mean + 1.5 × std dev`), distinguished from verified ground incidents.
- **City Environmental Score**: Transparent 0–100 composite index (US AQI 50%, PM2.5 25%, PM10 15%, NO₂/O₃ 10%) with weight re-normalization when indicators are missing.
- **Personalized Daily Air Action Plan**: Data-driven Morning (`06:00–12:00`), Afternoon (`12:00–18:00`), and Evening (`18:00–24:00`) guidance.
- **Eco-Challenges**: 5 actionable sustainability challenges persisted in SQLite.
- **Explainable AI Insights**: Displays data used, main reasoning, qualitative confidence (`high`/`moderate`/`low` with reason — never fake percentages), and limitations for every AI reply.
- **Pollution Awareness Mode**: Interactive cards explaining PM2.5, PM10, O₃, NO₂, SO₂, and CO sources and precautions.

---

## 5. System Architecture & Diagrams

### 5.1 Hybrid Environmental & AI Architecture
```mermaid
flowchart TD
    UI["Citizen Browser (HTML5, CSS3, Vanilla JS, Chart.js, Leaflet)"]
    API["Flask App & 15 Route Blueprints"]
    CACHE["In-Memory TTL Cache (5 min AQ / 10 min Geo)"]
    OM["Open-Meteo APIs (Air Quality, Weather, Geocoding)"]
    DB[("SQLite Database (nirikshan.db)")]
    RULES["Deterministic Intelligence Engine (US EPA AQI, Spike Detector, DEFRA CO2, Exposure)"]
    CAP{"GEMINI_API_KEY Set and Daily Cap Below 200?"}
    GEM["Google Gen AI SDK (gemini-2.0-flash JSON Mode)"]
    VAL{"JSON Schema Valid?"}
    FB["Deterministic Rule-Based Fallback Assistant"]

    UI <-->|"REST JSON Envelope"| API
    API --> CACHE
    CACHE -->|"Cache Miss"| OM
    API <--> DB
    OM --> RULES
    RULES --> CAP
    CAP -->|"Yes"| GEM
    CAP -->|"No"| FB
    GEM --> VAL
    VAL -->|"Valid"| API
    VAL -->|"Invalid / Timeout / Error"| FB
    FB --> API
```

### 5.2 Nirikshan AI Assistant Request & Safety Sequence
```mermaid
sequenceDiagram
    actor User
    participant UI as "Assistant UI (assistant.js)"
    participant Route as "POST /api/assistant/chat"
    participant OM as "Open-Meteo Service"
    participant DB as "SQLite (chat_history & quota)"
    participant AI as "Gemini Service (gemini-2.0-flash)"
    participant FB as "Fallback Service"

    User->>UI: "Ask question (e.g., Safe to jog in Pune?)"
    UI->>Route: "POST {message, latitude, longitude, activity_type, health_category}"
    Route->>OM: "Fetch current AQ, pollutants, weather & forecast"
    OM-->>Route: "Normalized readings (nulls preserved)"
    Route->>DB: "Save user message + check daily Gemini call count"
    alt "Key configured and count < 200"
        Route->>AI: "Send structured US_EPA JSON context (10s timeout)"
        alt "Valid JSON matching schema"
            AI-->>Route: "Validated AI JSON + prompt SHA-256 log"
        else "Timeout or malformed JSON"
            AI->>FB: "Trigger deterministic fallback"
            FB-->>Route: "Verified rule-based JSON"
        end
    else "No key or cap reached"
        Route->>FB: "Generate deterministic rule-based JSON"
        FB-->>Route: "Verified rule-based JSON"
    end
    Route->>DB: "Persist assistant response & metadata"
    Route-->>UI: "{ok: true, data, meta}"
    UI-->>User: "Render answer bubble + Explainable AI panel"
```

### 5.3 Frontend Navigation & Citizen Workflow Map
```mermaid
flowchart LR
    TOP["Topbar: Open-Meteo City Search + Permission Geolocation + Theme Toggle"]
    TOP --> D["Overview (/dashboard)"]
    TOP --> A["AI Air Assistant (/assistant)"]
    TOP --> M["Pollution Map (/map)"]
    TOP --> H["Health, Exposure & Awareness (/health)"]
    TOP --> C["CleanRoute AI (/commute)"]
    TOP --> I["Indoor Air Guardian (/indoor)"]
    TOP --> AN["Pollution Analytics (/analytics)"]
    TOP --> S["EcoImpact & Challenges (/sustainability)"]
    TOP --> CC["City Comparison (/cities)"]
    TOP --> AL["Smart Alerts (/alerts)"]
    TOP --> ST["Settings (/settings)"]
```

---

## 6. Database Entity-Relationship Diagram

The SQLite schema ([database/schema.sql](database/schema.sql)) uses standard SQL types for seamless migration to MySQL/PostgreSQL:

```mermaid
erDiagram
    user_preferences {
        INTEGER id PK
        TEXT theme
        TEXT default_city
        REAL default_lat
        REAL default_lon
        TEXT health_category
        TIMESTAMP updated_at
    }
    saved_cities {
        INTEGER id PK
        TEXT name
        REAL latitude
        REAL longitude
        TEXT country
        TEXT admin1
        TIMESTAMP created_at
    }
    chat_history {
        INTEGER id PK
        TEXT role
        TEXT content
        TEXT city
        INTEGER used_fallback
        TEXT metadata_json
        TIMESTAMP created_at
    }
    air_quality_snapshots {
        INTEGER id PK
        TEXT city
        REAL latitude
        REAL longitude
        INTEGER us_aqi
        REAL pm2_5
        REAL pm10
        REAL o3
        REAL no2
        REAL so2
        REAL co
        REAL temperature
        REAL humidity
        REAL wind_speed
        TEXT data_source
        TIMESTAMP fetched_at
    }
    alerts {
        INTEGER id PK
        TEXT city
        REAL latitude
        REAL longitude
        TEXT metric
        REAL threshold
        INTEGER active
        TIMESTAMP last_triggered_at
        TIMESTAMP created_at
    }
    sustainability_activities {
        INTEGER id PK
        TEXT activity_type
        REAL distance_km
        REAL co2_saved_g
        TEXT notes
        TIMESTAMP created_at
    }
    eco_challenges {
        INTEGER id PK
        TEXT code UK
        TEXT title
        TEXT description
        TEXT category
        TEXT estimated_impact
        INTEGER completed
        TIMESTAMP completed_at
    }
    api_usage_counters {
        TEXT usage_date PK
        TEXT service_name PK
        INTEGER call_count
    }
```

---

## 7. Project Directory Structure

```text
Nirikshan-Navigator/
├── app.py                              # Flask application factory & error handlers
├── config.py                           # Environment-driven dev/prod/test config
├── requirements.txt                    # Python dependencies (Flask, google-genai, pytest...)
├── Procfile                            # Gunicorn start command for Render
├── runtime.txt                         # Python 3.11.9 runtime pin
├── render.yaml                         # Render deployment blueprint
├── .env.example                        # Safe environment template (no secrets)
├── .gitignore                          # Excludes .env, venv, __pycache__, *.db, logs
├── README.md                           # Full project documentation
│
├── backend/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── database.py                 # SQLite initialization & CRUD repository
│   ├── routes/
│   │   ├── __init__.py                 # Shared coordinate extractor & blueprint registry
│   │   ├── air_quality.py              # GET /api/air-quality
│   │   ├── alerts.py                   # GET/POST/DELETE /api/alerts
│   │   ├── analytics.py                # GET /api/analytics/history
│   │   ├── assistant.py                # POST /api/assistant/chat, GET/DELETE history
│   │   ├── cities.py                   # POST /api/cities/compare, CRUD saved cities
│   │   ├── commute.py                  # POST /api/commute/compare
│   │   ├── dashboard.py                # GET /api/dashboard
│   │   ├── exposure.py                 # POST /api/exposure/analyze
│   │   ├── forecast.py                 # GET /api/forecast
│   │   ├── geocoding.py                # GET /api/geocode
│   │   ├── health.py                   # GET /api/health, GET/POST /api/preferences
│   │   ├── indoor.py                   # POST /api/indoor/analyze
│   │   ├── pages.py                    # HTML template routes
│   │   ├── recommendations.py          # POST /api/recommendations & /api/health/analyze
│   │   └── sustainability.py           # POST calculate, GET summary, challenges toggle
│   ├── services/
│   │   ├── __init__.py
│   │   ├── aqi_service.py              # US EPA AQI bands, dominant pollutant, City Score
│   │   ├── commute_service.py          # Haversine straight-line + scoring + DEFRA CO2
│   │   ├── exposure_service.py         # PM2.5 x duration relative indicator
│   │   ├── fallback_service.py         # Deterministic AI assistant fallback
│   │   ├── forecast_service.py         # Activity windows, Spike Detector, weather summary
│   │   ├── gemini_service.py           # google-genai SDK client + JSON validator
│   │   ├── geocoding_service.py        # Open-Meteo Geocoding wrapper + cache
│   │   ├── indoor_service.py           # Indoor Air Guardian rule engine
│   │   ├── open_meteo_service.py       # Open-Meteo AQ + Weather normalization
│   │   ├── recommendation_service.py   # Health Intelligence + Daily Air Action Plan
│   │   └── sustainability_service.py   # DEFRA CO2 calculator + weekly score
│   └── utils/
│       ├── __init__.py
│       ├── cache.py                    # Thread-safe in-memory TTL cache
│       ├── constants.py                # US EPA breakpoints, DEFRA CO2 factors, seeds
│       ├── helpers.py                  # JSON envelopes, Haversine, UTC timestamps
│       └── validators.py               # Coordinate, city, float & text validation
│
├── database/
│   └── schema.sql                      # Standard SQLite/MySQL-friendly schema
│
├── frontend/
│   ├── templates/                      # 12 Jinja2 HTML5 templates (base + 11 views)
│   └── static/
│       ├── css/                        # style.css, components.css, dashboard.css, responsive.css
│       ├── js/                         # api.js, app.js + 11 modular view controllers
│       └── images/logo.svg             # Custom vector logo
│
├── tests/                              # 32 offline pytest tests with mocked APIs
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_aqi.py
│   ├── test_assistant.py
│   ├── test_recommendations.py
│   ├── test_exposure.py
│   └── test_database.py
│
└── docs/
    ├── ARCHITECTURE.md
    ├── API_DOCUMENTATION.md
    ├── TESTING.md
    ├── DATA_SOURCES.md
    └── STATUS.md                       # Honest source-of-truth implementation status
```

---

## 8. Technology Stack

| Layer | Technologies Used | Purpose |
|---|---|---|
| **Frontend** | HTML5, CSS3, Vanilla JS, Chart.js 4, Leaflet.js 1.9, OpenStreetMap | Lightweight, zero-build, responsive dark/light SaaS interface |
| **Backend** | Python 3.11, Flask 3.0, Flask-CORS, Requests, Python-dotenv, Gunicorn | Modular REST API, server-rendered templates, security headers |
| **AI Engine** | Google Gen AI SDK (`google-genai`), `gemini-2.0-flash`, Deterministic Fallback | Context-grounded JSON explanations with schema validation & quota cap |
| **Data Feeds** | Open-Meteo Air Quality, Weather Forecast, and Geocoding APIs | Real-time modelled pollutants, weather dispersion, and coordinates |
| **Database** | SQLite (`database/nirikshan.db`) | Guest preferences, favorite cities, chat history, snapshots, alerts, eco-impact |
| **Testing** | Pytest, `unittest.mock.patch` | 24 deterministic offline unit & integration tests |

---

## 9. Scientific Methodology & Transparency

### 9.1 US EPA AQI Standard (Explicit Disclosure)
Open-Meteo returns `us_aqi` and `european_aqi`; it does **not** return Indian CPCB AQI. Accordingly, every AQI value is labelled **US AQI** (`US_EPA`) and never mixed with CPCB thresholds:

| US AQI Range | Category | Risk Level | Color |
|---|---|---|---|
| `0 – 50` | Good | `LOW` | `#10B981` |
| `51 – 100` | Moderate | `MODERATE` | `#F59E0B` |
| `101 – 150` | Unhealthy for Sensitive Groups | `MODERATE` | `#F97316` |
| `151 – 200` | Unhealthy | `HIGH` | `#EF4444` |
| `201 – 300` | Very Unhealthy | `HIGH` | `#A855F7` |
| `301+` | Hazardous | `HIGH` | `#7F1D1D` |

### 9.2 UK DEFRA 2023 CO₂ Emission Factors (EcoImpact & CleanRoute)
All CO₂ savings are **estimated using published emission factors** via `Savings (g) = (192 - chosen_mode_factor) × distance_km`:

| Mode | g CO₂ / km | Source |
|---|---|---|
| Petrol car (average baseline) | `192` | UK DEFRA 2023 |
| Carpool (2 occupants) | `96` | Derived (`192 / 2`, UK DEFRA 2023) |
| Public bus (average occupancy) | `82` | UK DEFRA 2023 |
| Metro / rail | `41` | UK DEFRA 2023 |
| Cycling / Walking | `0` | Zero tailpipe emissions |

### 9.3 Exposure Indicator, City Score & CleanRoute Formulas
- **Personal Exposure Indicator**: `PM2.5 (µg/m³) × Duration (hours)` — strictly a relative comparison metric (never a medical dose or clinical risk score). Refuses calculation if `pm2_5` is missing.
- **City Environmental Score (0–100)**: Weighted composite (`US AQI` 50%, `PM2.5` 25%, `PM10` 15%, `NO₂/O₃` 10%) with weights re-normalized when any indicator is unavailable; explicitly not an official government rating.
- **CleanRoute AI**: Distances are straight-line Haversine distances (`km`), scored by 45% city-scale exposure, 35% CO₂ intensity, and 20% estimated travel time using ~11 km Open-Meteo grid data.
- **Statistical Spike Detector**: Flags hourly step jumps `>= 25 US AQI` or values `> mean + 1.5 × std dev`, distinguished from verified ground pollution incidents.

---

## 10. REST API Reference

Every endpoint returns the standardized JSON envelope:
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

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Liveness, SQLite health, and Gemini configuration status |
| `GET` | `/api/dashboard?latitude=&longitude=&city=` | Bundled AQI, pollutants, weather, City Score, insights, Daily Plan |
| `GET` | `/api/air-quality?latitude=&longitude=` | Normalized current Open-Meteo AQ & weather |
| `GET` | `/api/geocode?city=` | Open-Meteo location search |
| `GET` | `/api/forecast?latitude=&longitude=&activity=` | 24h/4-day outlook, Activity Planner, Spike Detector |
| `POST` | `/api/assistant/chat` | Grounded Gemini AI or deterministic fallback chat |
| `GET` / `DELETE` | `/api/assistant/history` | Fetch or clear SQLite chat history |
| `POST` | `/api/recommendations` | Health advisory + Daily Air Action Plan |
| `POST` | `/api/health/analyze` | Sensitivity-profile risk level (`LOW`/`MODERATE`/`HIGH`) |
| `POST` | `/api/exposure/analyze` | PM2.5 (`µg/m³`) × duration (`hours`) relative comparison |
| `POST` | `/api/commute/compare` | CleanRoute Haversine + grid AQ + UK DEFRA CO₂ comparison |
| `POST` | `/api/indoor/analyze` | Rule-based indoor ventilation & dust/smoke advisory |
| `POST` | `/api/sustainability/calculate` | Record & calculate estimated CO₂ savings |
| `GET` | `/api/sustainability/summary` | Weekly/monthly totals, score & challenges |
| `POST` | `/api/sustainability/challenges/<code>/toggle` | Toggle eco-challenge status |
| `GET` | `/api/analytics/history?latitude=&longitude=&days=7` | Stored SQLite snapshots & spike events |
| `POST` | `/api/cities/compare` | Side-by-side comparison for 2–5 cities |
| `GET` / `POST` / `DELETE` | `/api/cities/saved` | Manage saved favorite cities |
| `GET` / `POST` / `DELETE` | `/api/alerts` | Manage custom threshold alert rules |
| `GET` / `POST` | `/api/preferences` | Manage guest theme, default city & health profile |

---

## 11. Installation & Local Setup

```bash
# 1. Clone repository
git clone https://github.com/sanketgudade/Nirikshan_Navigator.git
cd Nirikshan_Navigator

# 2. Create & activate virtual environment
python -m venv venv
# Windows CMD:
venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment (never commit .env)
copy .env.example .env   # Linux/macOS: cp .env.example .env
```

Edit `.env`:
```ini
FLASK_ENV=development
FLASK_SECRET_KEY=replace-with-long-random-string
GEMINI_API_KEY=           # Optional: Google AI Studio key (AIza...); fallback works if empty
DATABASE_PATH=database/nirikshan.db
```

Start the server:
```bash
python app.py
```
Visit `http://127.0.0.1:5000`.

---

## 12. Testing & Quality Assurance

Run the automated offline test suite (all external HTTP & Gemini calls are mocked via `unittest.mock.patch`):
```bash
pytest -v tests/
```

See [docs/TESTING.md](docs/TESTING.md) for the complete 32-test coverage map and manual mobile (`375px`), keyboard navigation, and `prefers-reduced-motion` QA steps, and see [docs/STATUS.md](docs/STATUS.md) for current verification status.

---

## 13. Evaluator Quick-Start & Demonstration Walkthrough

### Sample Inputs for Evaluators (All Live Open-Meteo Data — Zero Mocked Readings)
| Feature | Sample Input to Try | Expected Output |
|---|---|---|
| **Quick Indian Cities** (`/dashboard`) | Click `Pune`, `Delhi`, `Mumbai`, or `Bengaluru` preset chip | Live Open-Meteo US AQI, 24h Chart.js curve, 6 pollutants, City Score |
| **Nirikshan AI** (`/assistant`) | Profile: `Family (Young Kids & Senior Citizens)` · Prompt: *"Should children play outdoors today?"* | Grounded answer + Explainable AI panel (data used, reasoning, limitations) |
| **Health & Exposure** (`/health`) | Category: `Daily Office Commuter` · Exposure duration: `1.5` hrs | `LOW`/`MODERATE`/`HIGH` advisory, best outdoor windows & `PM2.5 × 1.5` indicator |
| **CleanRoute AI** (`/commute`) | Origin: `Pune` · Destination: `Pimpri-Chinchwad` | Haversine distance, grid AQ exposure, UK DEFRA 2023 CO₂ savings & mode ranking |
| **Indoor Air Guardian** (`/indoor`) | Ventilation: `Poor`, Cooking: `High`, Filtration: `HEPA` | Ventilation timing, exhaust, dust/smoke, filter & indoor plants/habits guidance |
| **EcoImpact** (`/sustainability`) | Mode: `Metro / Rail`, Distance: `10` km | Estimated `1,510 g` CO₂ avoided vs. petrol car (UK DEFRA 2023) |

### Step-by-Step Demo Flow

1. Open `/dashboard` for **Pune, Maharashtra** and inspect live Open-Meteo **US AQI**, gauge, weather, City Environmental Score, and Daily Air Action Plan.
2. Check the **Dominant Pollutant** and **6 Pollutant Cards** (noting explicit provenance tags and `"Not available"` for any null feed).
3. Open **Nirikshan AI** (`/assistant`) and ask: *"Is it safe to go jogging in Pune today?"* — inspect the response and the **Explainable AI Panel** (data used, reasoning, qualitative confidence, limitations).
4. Open **Health Intelligence** (`/health`) to switch sensitivity categories, check the **Smart Outdoor Activity Planner**, compute a **Personal Exposure Indicator**, and browse **Pollution Awareness Mode**.
5. Open **Pollution Map** (`/map`) to inspect the ~11 km grid marker or click nearby coordinates.
6. Open **Pollution Analytics** (`/analytics`) for Chart.js 24h trends, Spike Detector, and stored snapshot history.
7. Open **CleanRoute** (`/commute`) to compare Pune → Pimpri-Chinchwad commute options.
8. Open **Indoor Air Guardian** (`/indoor`) and **EcoImpact** (`/sustainability`) to log a metro/cycling commute and complete an Eco-Challenge.

---

## 14. Deployment Guide (Render)

The repository includes [Procfile](Procfile), [runtime.txt](runtime.txt), and [render.yaml](render.yaml):
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60`
- **Health Check Path:** `/api/health`
- **Environment Variables:** `FLASK_ENV=production`, `FLASK_SECRET_KEY` (generated), `GEMINI_API_KEY` (optional)

> **Persistence Warning:** Render's free-tier filesystem is ephemeral, so `database/nirikshan.db` resets across deploys/restarts. For persistent production storage, attach a Render Persistent Disk or adapt [backend/models/database.py](backend/models/database.py) to managed PostgreSQL/MySQL using environment variables.

---

## 15. Security & Privacy Engineering
- API credentials and secrets are read strictly from environment variables; `.env`, `*.db`, `venv/`, and logs are excluded via [.gitignore](.gitignore).
- Guest mode by default — no unnecessary personal information is collected.
- All user inputs (coordinates, city queries, thresholds, durations, chat messages) undergo server-side validation and sanitization ([validators.py](backend/utils/validators.py)).
- Frontend DOM rendering escapes dynamic values via `NirikshanApp.escapeHtml()` / `textContent` to prevent XSS.
- Security headers (`Content-Security-Policy`, `Permissions-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`), `1 MB` payload cap (`413`), per-IP AI rate limiting (`429`), `NaN`/`Inf` rejection, and same-origin production CORS default protect all endpoints.
- Gemini prompts are logged only by 16-char SHA-256 hash, latency, and fallback flag — never raw prompt text or API keys.

---

## 16. Limitations, Non-Goals & Future Scope

### Current Limitations
- Displays **US EPA AQI** from Open-Meteo; Indian CPCB AQI is not provided by the upstream API.
- Open-Meteo provides ~11 km atmospheric grid estimates rather than physical street-level sensor readings.
- CleanRoute calculates straight-line Haversine distances rather than street-network routing.
- Alerts are evaluated on demand during data requests (no continuous background daemon).
- See [docs/STATUS.md](docs/STATUS.md) for full execution/verification status.

### Intentional Non-Goals
Guest-only mode (no user registration/OAuth), no WebSocket push servers, no background cron jobs, no custom ML model training, no payments, English-only UI, no email/SMS delivery.

### Future Scope
- Official CPCB / OpenAQ ground station integration where openly licensed
- Street-level routing via OSRM / OpenRouteService
- Optional managed MySQL/PostgreSQL backend via environment configuration
