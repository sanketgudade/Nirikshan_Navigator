-- Nirikshan Navigator SQLite Schema
-- Designed with standard SQL types for straightforward future migration to MySQL/PostgreSQL.

CREATE TABLE IF NOT EXISTS saved_cities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    country TEXT,
    admin1 TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_saved_cities_coords
    ON saved_cities(name, latitude, longitude);

CREATE TABLE IF NOT EXISTS user_preferences (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    theme TEXT DEFAULT 'dark',
    default_city TEXT DEFAULT 'Pune',
    default_lat REAL DEFAULT 18.5204,
    default_lon REAL DEFAULT 73.8567,
    health_category TEXT DEFAULT 'general_adult',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT OR IGNORE INTO user_preferences (id, theme, default_city, default_lat, default_lon, health_category)
VALUES (1, 'dark', 'Pune', 18.5204, 73.8567, 'general_adult');

CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    city TEXT,
    used_fallback INTEGER DEFAULT 0,
    metadata_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS air_quality_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city TEXT,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    us_aqi INTEGER,
    pm2_5 REAL,
    pm10 REAL,
    o3 REAL,
    no2 REAL,
    so2 REAL,
    co REAL,
    temperature REAL,
    humidity REAL,
    wind_speed REAL,
    data_source TEXT DEFAULT 'open-meteo',
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_aqs_latlon_time
    ON air_quality_snapshots(latitude, longitude, fetched_at);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    metric TEXT NOT NULL CHECK (metric IN ('us_aqi', 'pm2_5', 'pm10')),
    threshold REAL NOT NULL,
    active INTEGER DEFAULT 1,
    last_triggered_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sustainability_activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_type TEXT NOT NULL CHECK (activity_type IN ('bus', 'metro', 'cycle', 'walk', 'carpool')),
    distance_km REAL NOT NULL,
    co2_saved_g REAL NOT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS eco_challenges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    category TEXT,
    estimated_impact TEXT,
    completed INTEGER DEFAULT 0,
    completed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS api_usage_counters (
    usage_date TEXT NOT NULL,
    service_name TEXT NOT NULL,
    call_count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (usage_date, service_name)
);
