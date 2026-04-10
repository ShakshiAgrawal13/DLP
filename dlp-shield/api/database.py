import sqlite3
import os
from typing import Dict, Any, List

# Use absolute path based on this module's directory to avoid CWD-dependency issues
_DIR = os.path.dirname(os.path.abspath(__file__))

def get_db_path() -> str:
    env_path = os.getenv("DB_PATH")
    if env_path:
        return env_path
    # Default: place incidents.db one level up (in dlp-shield/) alongside .env
    return os.path.join(_DIR, "..", "incidents.db")

def init_db():
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            user_id TEXT,
            destination TEXT,
            text_preview TEXT,
            risk_score REAL,
            action TEXT,
            reason TEXT,
            latency_ms REAL DEFAULT 0.0
        )
    ''')
    conn.commit()
    conn.close()

def save_incident(
    action: str,
    reason: str,
    risk_score: float,
    user_id: str,
    destination: str,
    text_preview: str,
    timestamp: str,
    latency_ms: float = 0.0
):
    """Persist a DLP analysis result to the database."""
    # Store only first 50 chars of text_preview for privacy
    preview = text_preview[:50] if text_preview else ""
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO incidents (timestamp, user_id, destination, text_preview, risk_score, action, reason, latency_ms)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (timestamp, user_id, destination, preview, risk_score, action, reason, latency_ms))
    conn.commit()
    conn.close()

def get_recent_incidents(limit: int = 100) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, timestamp, user_id, destination, text_preview, risk_score, action, reason, latency_ms
        FROM incidents
        ORDER BY id DESC
        LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for row in rows:
        result.append({
            "id": row[0],
            "timestamp": row[1],
            "user_id": row[2],
            "destination": row[3],
            "text_preview": row[4],
            "risk_score": row[5],
            "action": row[6],
            "reason": row[7],
            "latency_ms": row[8] if len(row) > 8 else 0.0
        })
    return result

def get_stats() -> Dict[str, Any]:
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM incidents")
    total = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM incidents WHERE action = 'BLOCKED'")
    blocked = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM incidents WHERE action = 'ALLOWED'")
    allowed = cursor.fetchone()[0]
    # Compute real average latency from stored values
    cursor.execute("SELECT AVG(latency_ms) FROM incidents WHERE latency_ms IS NOT NULL")
    avg_row = cursor.fetchone()
    avg_latency = float(avg_row[0]) if avg_row and avg_row[0] is not None else 0.0
    conn.close()
    
    return {
        "total": total,
        "blocked": blocked,
        "allowed": allowed,
        "avg_latency": avg_latency
    }

# Database initialized manually or via lifespan.
