"""Domain constants, US EPA AQI breakpoints, and UK DEFRA 2023 CO2 emission factors."""

AQI_STANDARD = "US_EPA"
AQI_STANDARD_LABEL = "US AQI"
AQI_STANDARD_NOTE = (
    "This platform currently displays US EPA AQI. "
    "CPCB (India) AQI is not provided by the current data source."
)

# Shared US EPA AQI band upper bounds (single source of truth)
US_AQI_GOOD_MAX = 50
US_AQI_MODERATE_MAX = 100
US_AQI_SENSITIVE_MAX = 150

# US EPA AQI Categories (Addendum C — strictly US EPA, never mixed with CPCB)
US_EPA_CATEGORIES = [
    {
        "min": 0,
        "max": 50,
        "category": "Good",
        "color": "#10B981",
        "risk_level": "LOW",
        "interpretation": "Air quality is satisfactory and poses little or no risk for most people.",
    },
    {
        "min": 51,
        "max": 100,
        "category": "Moderate",
        "color": "#F59E0B",
        "risk_level": "MODERATE",
        "interpretation": (
            "Air quality is acceptable; however, some pollutants may pose a moderate "
            "concern for a small number of unusually sensitive people."
        ),
    },
    {
        "min": 101,
        "max": 150,
        "category": "Unhealthy for Sensitive Groups",
        "color": "#F97316",
        "risk_level": "MODERATE",
        "interpretation": (
            "Members of sensitive groups (children, older adults, and people with heart "
            "or lung sensitivities) may experience health effects."
        ),
    },
    {
        "min": 151,
        "max": 200,
        "category": "Unhealthy",
        "color": "#EF4444",
        "risk_level": "HIGH",
        "interpretation": (
            "Everyone may begin to experience health effects; sensitive groups may "
            "experience more serious effects."
        ),
    },
    {
        "min": 201,
        "max": 300,
        "category": "Very Unhealthy",
        "color": "#A855F7",
        "risk_level": "HIGH",
        "interpretation": (
            "Health alert: the risk of health effects is increased for everyone."
        ),
    },
    {
        "min": 301,
        "max": 500,
        "category": "Hazardous",
        "color": "#7F1D1D",
        "risk_level": "HIGH",
        "interpretation": (
            "Health warning of emergency conditions: everyone is more likely to be affected."
        ),
    },
]

# US EPA PM2.5 (µg/m³) & PM10 (µg/m³) sub-index breakpoints for fallback calculation
PM25_BREAKPOINTS = [
    (0.0, 9.0, 0, 50),
    (9.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 125.4, 151, 200),
    (125.5, 225.4, 201, 300),
    (225.5, 500.4, 301, 500),
]

PM10_BREAKPOINTS = [
    (0, 54, 0, 50),
    (55, 154, 51, 100),
    (155, 254, 101, 150),
    (255, 354, 151, 200),
    (355, 424, 201, 300),
    (425, 604, 301, 500),
]

# Reference thresholds (µg/m³) used to compare pollutant severity when identifying dominant pollutant
POLLUTANT_METADATA = {
    "pm2_5": {
        "label": "PM2.5",
        "full_name": "Fine Particulate Matter (≤2.5 µm)",
        "unit": "µg/m³",
        "reference_threshold": 35.4,
        "summary": "Tiny inhalable particles from traffic, combustion, dust, and secondary aerosols.",
        "sources": "Vehicle exhaust, biomass/waste burning, power generation, construction dust.",
        "precautions": "Prefer cleaner indoor air during peaks and reduce strenuous outdoor exertion when elevated.",
    },
    "pm10": {
        "label": "PM10",
        "full_name": "Coarse Particulate Matter (≤10 µm)",
        "unit": "µg/m³",
        "reference_threshold": 154.0,
        "summary": "Inhalable dust, pollen, and road particles that can irritate airways.",
        "sources": "Road dust resuspension, construction, industrial activity, windblown soil.",
        "precautions": "Avoid dusty corridors and keep windows closed during windy dusty episodes.",
    },
    "ozone": {
        "label": "O₃",
        "full_name": "Ground-Level Ozone",
        "unit": "µg/m³",
        "reference_threshold": 140.0,
        "summary": "Secondary pollutant formed when sunlight reacts with NOx and VOCs, often peaking in afternoons.",
        "sources": "Photochemical reactions from vehicle and industrial emissions in sunlight.",
        "precautions": "Schedule outdoor exercise in early morning or later evening when O₃ tends to be lower.",
    },
    "nitrogen_dioxide": {
        "label": "NO₂",
        "full_name": "Nitrogen Dioxide",
        "unit": "µg/m³",
        "reference_threshold": 100.0,
        "summary": "Traffic-linked gas that irritates airways and contributes to smog and ozone.",
        "sources": "Motor vehicle engines, diesel traffic, fossil-fuel power plants.",
        "precautions": "Avoid walking or cycling immediately alongside congested arterial roads.",
    },
    "sulphur_dioxide": {
        "label": "SO₂",
        "full_name": "Sulphur Dioxide",
        "unit": "µg/m³",
        "reference_threshold": 196.0,
        "summary": "Pungent gas from sulfur-containing fuels that can irritate respiratory passages.",
        "sources": "Coal/oil combustion, industrial boilers, smelting.",
        "precautions": "Limit exposure near industrial zones during high readings.",
    },
    "carbon_monoxide": {
        "label": "CO",
        "full_name": "Carbon Monoxide",
        "unit": "µg/m³",
        "reference_threshold": 10000.0,
        "summary": "Colorless gas produced by incomplete fuel combustion.",
        "sources": "Traffic congestion, idling engines, indoor unvented combustion.",
        "precautions": "Ensure proper ventilation indoors and avoid idling traffic areas.",
    },
}

# UK DEFRA 2023 CO2 emission factors (Addendum F)
CO2_G_PER_KM = {
    "car": 192.0,      # Petrol car (avg), UK DEFRA 2023
    "bus": 82.0,       # Public bus (avg occupancy), UK DEFRA 2023
    "metro": 41.0,     # Metro / rail, UK DEFRA 2023
    "cycle": 0.0,      # Zero tailpipe emissions
    "walk": 0.0,       # Zero tailpipe emissions
    "carpool": 96.0,   # Derived: petrol car shared by 2 occupants (192 / 2)
}

CO2_METHODOLOGY = [
    {"mode": "Petrol car (avg)", "key": "car", "g_co2_per_km": 192, "source": "UK DEFRA 2023"},
    {"mode": "Carpool (2 occupants)", "key": "carpool", "g_co2_per_km": 96, "source": "Derived from UK DEFRA 2023 (192 / 2)"},
    {"mode": "Public bus (avg occupancy)", "key": "bus", "g_co2_per_km": 82, "source": "UK DEFRA 2023"},
    {"mode": "Metro / rail", "key": "metro", "g_co2_per_km": 41, "source": "UK DEFRA 2023"},
    {"mode": "Cycling / Walking", "key": "cycle", "g_co2_per_km": 0, "source": "Zero tailpipe emission"},
]

# Typical urban average speeds (km/h) for commute time approximation
COMMUTE_SPEED_KMH = {
    "walk": 4.8,
    "cycle": 15.0,
    "bus": 20.0,
    "metro": 34.0,
    "car": 26.0,
    "carpool": 25.0,
}

# Relative breathing/inhalation-rate multiplier for non-clinical relative exposure indicator
ACTIVITY_VENTILATION_FACTORS = {
    "resting": 1.0,
    "walking": 1.4,
    "commuting_transit": 1.1,
    "cycling": 2.2,
    "jogging": 2.5,
    "outdoor_work": 1.8,
}

HEALTH_CATEGORIES = {
    "general_adult": "General Adult",
    "daily_office_commuter": "Daily Office Commuter",
    "family_kids_seniors": "Family (Young Kids & Senior Citizens)",
    "child": "Child",
    "older_adult": "Older Adult",
    "outdoor_worker": "Outdoor Worker",
    "frequent_exerciser": "Frequent Exerciser",
    "respiratory_sensitive": "Respiratory-Sensitive Individual",
    "cardiovascular_sensitive": "Cardiovascular-Sensitive Individual",
}

DEFAULT_ECO_CHALLENGES = [
    {
        "code": "use_public_transport",
        "title": "Take Public Transport Today",
        "description": "Replace one solo car or two-wheeler commute with bus or metro rail.",
        "category": "Mobility",
        "estimated_impact": "Saves ~110–151 g CO₂ per km vs. average petrol car (UK DEFRA 2023).",
    },
    {
        "code": "avoid_unnecessary_trips",
        "title": "Combine Errands / Skip Unnecessary Trips",
        "description": "Batch errands into a single trip or handle one task remotely.",
        "category": "Mobility",
        "estimated_impact": "Eliminates ~192 g CO₂ per avoided petrol car km (UK DEFRA 2023).",
    },
    {
        "code": "cycle_short_distances",
        "title": "Walk or Cycle Under 3 km",
        "description": "Choose walking or cycling for short neighborhood trips during lower-AQI windows.",
        "category": "Active Travel",
        "estimated_impact": "Zero tailpipe emissions (0 g CO₂/km).",
    },
    {
        "code": "reduce_indoor_smoke",
        "title": "Smoke-Free & Exhaust-Vented Kitchen",
        "description": "Avoid indoor incense/tobacco smoke and run kitchen exhaust while cooking.",
        "category": "Indoor Air",
        "estimated_impact": "Helps limit indoor fine particle accumulation.",
    },
    {
        "code": "smart_ventilation_practice",
        "title": "Time Window Ventilation with Forecast",
        "description": "Open windows during comparatively lower outdoor PM2.5 hours and damp-dust surfaces.",
        "category": "Indoor Air",
        "estimated_impact": "Reduces indoor dust resuspension and outdoor peak infiltration.",
    },
]
