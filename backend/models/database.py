"""SQLite database initialization and repository operations."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from backend.utils.constants import DEFAULT_ECO_CHALLENGES

SCHEMA_FILE = Path(__file__).resolve().parents[2] / "database" / "schema.sql"


def get_connection(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with Row factory enabled."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    """Initialize SQLite tables and seed default guest preferences and eco-challenges."""
    schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")
    conn = get_connection(db_path)
    try:
        conn.executescript(schema_sql)
        for ch in DEFAULT_ECO_CHALLENGES:
            conn.execute(
                """
                INSERT OR IGNORE INTO eco_challenges
                (code, title, description, category, estimated_impact, completed)
                VALUES (?, ?, ?, ?, ?, 0)
                """,
                (
                    ch["code"],
                    ch["title"],
                    ch["description"],
                    ch["category"],
                    ch["estimated_impact"],
                ),
            )
        conn.commit()
    finally:
        conn.close()


def check_db_health(db_path: str) -> bool:
    """Verify database connectivity."""
    try:
        conn = get_connection(db_path)
        conn.execute("SELECT 1").fetchone()
        conn.close()
        return True
    except sqlite3.Error:
        return False


# --- Preferences ---

def get_preferences(db_path: str) -> Dict:
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM user_preferences WHERE id = 1").fetchone()
        return dict(row) if row else {
            "theme": "dark",
            "default_city": "Pune",
            "default_lat": 18.5204,
            "default_lon": 73.8567,
            "health_category": "general_adult",
        }
    finally:
        conn.close()


def update_preferences(db_path: str, updates: Dict) -> Dict:
    allowed = {"theme", "default_city", "default_lat", "default_lon", "health_category"}
    clean = {k: v for k, v in updates.items() if k in allowed and v is not None}
    if not clean:
        return get_preferences(db_path)
    assignments = ", ".join(f"{k} = ?" for k in clean)
    values = list(clean.values())
    conn = get_connection(db_path)
    try:
        conn.execute(
            f"UPDATE user_preferences SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = 1",
            values,
        )
        conn.commit()
        return get_preferences(db_path)
    finally:
        conn.close()


# --- Saved Cities ---

def list_saved_cities(db_path: str) -> List[Dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT id, name, latitude, longitude, country, admin1, created_at FROM saved_cities ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def save_city(db_path: str, name: str, lat: float, lon: float, country: str = "", admin1: str = "") -> Dict:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT OR IGNORE INTO saved_cities (name, latitude, longitude, country, admin1)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, lat, lon, country, admin1),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM saved_cities WHERE name = ? AND latitude = ? AND longitude = ?",
            (name, lat, lon),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def delete_saved_city(db_path: str, city_id: int) -> bool:
    conn = get_connection(db_path)
    try:
        cur = conn.execute("DELETE FROM saved_cities WHERE id = ?", (city_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# --- Air Quality Snapshots ---

def save_snapshot(db_path: str, snapshot: Dict) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO air_quality_snapshots
            (city, latitude, longitude, us_aqi, pm2_5, pm10, o3, no2, so2, co,
             temperature, humidity, wind_speed, data_source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot.get("city"),
                snapshot["latitude"],
                snapshot["longitude"],
                snapshot.get("us_aqi"),
                snapshot.get("pm2_5"),
                snapshot.get("pm10"),
                snapshot.get("o3"),
                snapshot.get("no2"),
                snapshot.get("so2"),
                snapshot.get("co"),
                snapshot.get("temperature"),
                snapshot.get("humidity"),
                snapshot.get("wind_speed"),
                snapshot.get("data_source", "open-meteo"),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_snapshots(db_path: str, lat: float, lon: float, days: int = 7, limit: int = 100) -> List[Dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT * FROM air_quality_snapshots
            WHERE ABS(latitude - ?) < 0.25 AND ABS(longitude - ?) < 0.25
              AND fetched_at >= datetime('now', ?)
            ORDER BY fetched_at ASC
            LIMIT ?
            """,
            (lat, lon, f"-{int(days)} days", int(limit)),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# --- Chat History ---

def add_chat_message(
    db_path: str, role: str, content: str, city: str = "", used_fallback: bool = False, metadata: Optional[Dict] = None
) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO chat_history (role, content, city, used_fallback, metadata_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                role,
                content,
                city,
                1 if used_fallback else 0,
                json.dumps(metadata) if metadata else None,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_chat_history(db_path: str, limit: int = 40) -> List[Dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT id, role, content, city, used_fallback, metadata_json, created_at FROM chat_history ORDER BY id DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        items = []
        for r in reversed(rows):
            item = dict(r)
            if item.get("metadata_json"):
                try:
                    item["metadata"] = json.loads(item["metadata_json"])
                except ValueError:
                    item["metadata"] = None
            else:
                item["metadata"] = None
            item.pop("metadata_json", None)
            items.append(item)
        return items
    finally:
        conn.close()


def clear_chat_history(db_path: str) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute("DELETE FROM chat_history")
        conn.commit()
    finally:
        conn.close()


# --- Alerts ---

def list_alerts(db_path: str) -> List[Dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM alerts ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_alert(
    db_path: str, city: str, metric: str, threshold: float, latitude: Optional[float] = None, longitude: Optional[float] = None
) -> Dict:
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO alerts (city, latitude, longitude, metric, threshold, active)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (city, latitude, longitude, metric, threshold),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM alerts WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def mark_alert_triggered(db_path: str, alert_id: int) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            "UPDATE alerts SET last_triggered_at = CURRENT_TIMESTAMP WHERE id = ?",
            (alert_id,),
        )
        conn.commit()
    finally:
        conn.close()


def delete_alert(db_path: str, alert_id: int) -> bool:
    conn = get_connection(db_path)
    try:
        cur = conn.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# --- Sustainability & Eco-Challenges ---

def add_sustainability_activity(
    db_path: str, activity_type: str, distance_km: float, co2_saved_g: float, notes: str = ""
) -> Dict:
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO sustainability_activities (activity_type, distance_km, co2_saved_g, notes)
            VALUES (?, ?, ?, ?)
            """,
            (activity_type, distance_km, co2_saved_g, notes),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM sustainability_activities WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def get_sustainability_activities(db_path: str, limit: int = 50) -> List[Dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM sustainability_activities ORDER BY created_at DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_eco_challenges(db_path: str) -> List[Dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM eco_challenges ORDER BY id ASC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def toggle_eco_challenge(db_path: str, code: str) -> Optional[Dict]:
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM eco_challenges WHERE code = ?", (code,)).fetchone()
        if not row:
            return None
        new_val = 0 if row["completed"] else 1
        conn.execute(
            """
            UPDATE eco_challenges
            SET completed = ?, completed_at = CASE WHEN ? = 1 THEN CURRENT_TIMESTAMP ELSE NULL END
            WHERE code = ?
            """,
            (new_val, new_val, code),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM eco_challenges WHERE code = ?", (code,)).fetchone()
        return dict(updated)
    finally:
        conn.close()


# --- API Daily Rate Cap Counter (Addendum D) ---

def get_daily_usage(db_path: str, service_name: str = "gemini") -> int:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT call_count FROM api_usage_counters WHERE usage_date = ? AND service_name = ?",
            (today, service_name),
        ).fetchone()
        return int(row["call_count"]) if row else 0
    finally:
        conn.close()


def increment_daily_usage(db_path: str, service_name: str = "gemini") -> int:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO api_usage_counters (usage_date, service_name, call_count)
            VALUES (?, ?, 1)
            ON CONFLICT(usage_date, service_name)
            DO UPDATE SET call_count = call_count + 1
            """,
            (today, service_name),
        )
        conn.commit()
        row = conn.execute(
            "SELECT call_count FROM api_usage_counters WHERE usage_date = ? AND service_name = ?",
            (today, service_name),
        ).fetchone()
        return int(row["call_count"]) if row else 1
    finally:
        conn.close()
