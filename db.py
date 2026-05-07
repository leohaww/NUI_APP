"""
NUI Enterprise — Database Module
MySQL Connection & Operations
Configure DB credentials via environment variables or edit defaults below.
"""

import mysql.connector
from mysql.connector import pooling
from datetime import datetime, timedelta
import json
import os

# ─── Configuration ────────────────────────────────────────────────────────────

DB_CONFIG = {
    'host':     os.environ.get('DB_HOST', 'localhost'),
    'port':     int(os.environ.get('DB_PORT', 3306)),
    'user':     os.environ.get('DB_USER', 'root'),
    'password': os.environ.get('DB_PASSWORD', 'your_password'),
    'database': os.environ.get('DB_NAME', 'nui_enterprise'),
    'charset':  'utf8mb4',
    'collation': 'utf8mb4_unicode_ci',
    'autocommit': True,
    'use_pure': True,
}

POOL_CONFIG = {
    **DB_CONFIG,
    'pool_name': 'nui_pool',
    'pool_size': 10,
    'pool_reset_session': True,
}

_pool = None

def _get_pool():
    global _pool
    if _pool is None:
        try:
            _pool = pooling.MySQLConnectionPool(**POOL_CONFIG)
        except Exception as e:
            print(f"[DB] Pool creation warning: {e}")
    return _pool

def get_db_connection():
    """Get a database connection from pool."""
    pool = _get_pool()
    if pool:
        return pool.get_connection()
    return mysql.connector.connect(**DB_CONFIG)

def execute_query(query, params=None, fetch=False, many=False):
    """Execute a query safely with error handling."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        if many and params:
            cursor.executemany(query, params)
        else:
            cursor.execute(query, params or ())
        if fetch:
            return cursor.fetchall()
        conn.commit()
        return cursor.lastrowid
    except mysql.connector.Error as e:
        print(f"[DB Error] {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# ─── Schema ───────────────────────────────────────────────────────────────────

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS nui_sessions (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    session_id  VARCHAR(64) UNIQUE NOT NULL,
    user_agent  TEXT,
    started_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    ended_at    DATETIME NULL,
    duration_s  INT DEFAULT 0,
    gesture_count INT DEFAULT 0,
    is_active   TINYINT(1) DEFAULT 1,
    INDEX idx_session_id (session_id),
    INDEX idx_started (started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS nui_gestures (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    session_id      VARCHAR(64) NOT NULL,
    gesture_type    ENUM('open_hand','grab','point','pinch','fist','peace','thumbs_up','swipe_left','swipe_right','zoom_in','zoom_out','rotate','unknown') DEFAULT 'unknown',
    confidence      FLOAT DEFAULT 0.0,
    hand_position   JSON,
    action_triggered VARCHAR(128),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_session (session_id),
    INDEX idx_gesture (gesture_type),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS nui_interactions (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    session_id      VARCHAR(64) NOT NULL,
    interaction_type VARCHAR(64),
    object_id       VARCHAR(128),
    parameters      JSON,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_session (session_id),
    INDEX idx_type (interaction_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS nui_errors (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    session_id  VARCHAR(64),
    error_type  VARCHAR(64),
    message     TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_session (session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS nui_analytics_daily (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    date_key        DATE UNIQUE NOT NULL,
    total_sessions  INT DEFAULT 0,
    total_gestures  INT DEFAULT 0,
    avg_duration    FLOAT DEFAULT 0.0,
    unique_users    INT DEFAULT 0,
    top_gesture     VARCHAR(64),
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_date (date_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
"""

def _ensure_database():
    """Create database if it does not exist."""
    cfg = {k: v for k, v in DB_CONFIG.items() if k != 'database'}
    try:
        conn = mysql.connector.connect(**cfg)
        cursor = conn.cursor()
        db_name = DB_CONFIG['database']
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[DB] Could not ensure database: {e}")

def init_db():
    """Initialize all tables."""
    _ensure_database()
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        for statement in SCHEMA_SQL.strip().split(';'):
            stmt = statement.strip()
            if stmt:
                cursor.execute(stmt)
        conn.commit()
        cursor.close()
        print("[DB] ✓ Schema initialized successfully")
    except Exception as e:
        print(f"[DB] Schema init error: {e}")
    finally:
        if conn:
            conn.close()

# ─── Session Operations ───────────────────────────────────────────────────────

def log_session(session_id: str, user_agent: str = '') -> int:
    return execute_query(
        "INSERT IGNORE INTO nui_sessions (session_id, user_agent) VALUES (%s, %s)",
        (session_id, user_agent)
    )

def update_session(session_id: str, duration_s: int, gesture_count: int):
    execute_query(
        """UPDATE nui_sessions SET ended_at=NOW(), duration_s=%s,
           gesture_count=%s, is_active=0 WHERE session_id=%s""",
        (duration_s, gesture_count, session_id)
    )

def get_sessions(limit: int = 20) -> list:
    rows = execute_query(
        """SELECT session_id, started_at, ended_at, duration_s,
                  gesture_count, is_active
           FROM nui_sessions ORDER BY started_at DESC LIMIT %s""",
        (limit,), fetch=True
    )
    result = []
    for r in (rows or []):
        row = dict(r)
        for k in ('started_at', 'ended_at'):
            if row.get(k):
                row[k] = row[k].isoformat()
        result.append(row)
    return result

# ─── Gesture Operations ───────────────────────────────────────────────────────

VALID_GESTURES = {
    'open_hand','grab','point','pinch','fist','peace',
    'thumbs_up','swipe_left','swipe_right','zoom_in',
    'zoom_out','rotate','unknown'
}

def log_gesture(session_id: str, gesture_type: str, confidence: float,
                hand_position: str, action_triggered: str = ''):
    if gesture_type not in VALID_GESTURES:
        gesture_type = 'unknown'
    return execute_query(
        """INSERT INTO nui_gestures
           (session_id, gesture_type, confidence, hand_position, action_triggered)
           VALUES (%s, %s, %s, %s, %s)""",
        (session_id, gesture_type, confidence, hand_position, action_triggered)
    )

def get_gestures(limit: int = 50, session_id: str = None) -> list:
    if session_id:
        rows = execute_query(
            """SELECT * FROM nui_gestures WHERE session_id=%s
               ORDER BY created_at DESC LIMIT %s""",
            (session_id, limit), fetch=True
        )
    else:
        rows = execute_query(
            "SELECT * FROM nui_gestures ORDER BY created_at DESC LIMIT %s",
            (limit,), fetch=True
        )
    result = []
    for r in (rows or []):
        row = dict(r)
        if row.get('created_at'):
            row['created_at'] = row['created_at'].isoformat()
        if row.get('hand_position') and isinstance(row['hand_position'], str):
            try:
                row['hand_position'] = json.loads(row['hand_position'])
            except:
                pass
        result.append(row)
    return result

def get_gesture_stats() -> dict:
    rows = execute_query(
        """SELECT gesture_type, COUNT(*) as count,
                  AVG(confidence) as avg_confidence
           FROM nui_gestures GROUP BY gesture_type ORDER BY count DESC""",
        fetch=True
    )
    total = execute_query(
        "SELECT COUNT(*) as total FROM nui_gestures", fetch=True
    )
    today = execute_query(
        """SELECT COUNT(*) as today FROM nui_gestures
           WHERE DATE(created_at)=CURDATE()""", fetch=True
    )
    return {
        'distribution': [dict(r) for r in (rows or [])],
        'total': (total or [{}])[0].get('total', 0),
        'today': (today or [{}])[0].get('today', 0),
    }

# ─── Interaction Operations ───────────────────────────────────────────────────

def save_interaction(session_id: str, interaction_type: str,
                     object_id: str, parameters: str) -> int:
    return execute_query(
        """INSERT INTO nui_interactions
           (session_id, interaction_type, object_id, parameters)
           VALUES (%s, %s, %s, %s)""",
        (session_id, interaction_type, object_id, parameters)
    )

def get_interactions(limit: int = 30) -> list:
    rows = execute_query(
        """SELECT * FROM nui_interactions
           ORDER BY created_at DESC LIMIT %s""",
        (limit,), fetch=True
    )
    result = []
    for r in (rows or []):
        row = dict(r)
        if row.get('created_at'):
            row['created_at'] = row['created_at'].isoformat()
        if row.get('parameters') and isinstance(row['parameters'], str):
            try:
                row['parameters'] = json.loads(row['parameters'])
            except:
                pass
        result.append(row)
    return result

# ─── System Stats ─────────────────────────────────────────────────────────────

def get_system_stats() -> dict:
    total_sessions = (execute_query(
        "SELECT COUNT(*) as c FROM nui_sessions", fetch=True) or [{}])[0].get('c', 0)
    active_sessions = (execute_query(
        "SELECT COUNT(*) as c FROM nui_sessions WHERE is_active=1", fetch=True) or [{}])[0].get('c', 0)
    total_gestures = (execute_query(
        "SELECT COUNT(*) as c FROM nui_gestures", fetch=True) or [{}])[0].get('c', 0)
    today_gestures = (execute_query(
        "SELECT COUNT(*) as c FROM nui_gestures WHERE DATE(created_at)=CURDATE()", fetch=True) or [{}])[0].get('c', 0)
    avg_duration = (execute_query(
        "SELECT AVG(duration_s) as a FROM nui_sessions WHERE duration_s>0", fetch=True) or [{}])[0].get('a', 0)
    total_interactions = (execute_query(
        "SELECT COUNT(*) as c FROM nui_interactions", fetch=True) or [{}])[0].get('c', 0)
    top_gesture = (execute_query(
        """SELECT gesture_type FROM nui_gestures
           GROUP BY gesture_type ORDER BY COUNT(*) DESC LIMIT 1""", fetch=True) or [{}])
    return {
        'total_sessions': total_sessions,
        'active_sessions': active_sessions,
        'total_gestures': total_gestures,
        'today_gestures': today_gestures,
        'avg_session_duration': round(float(avg_duration or 0), 1),
        'total_interactions': total_interactions,
        'top_gesture': (top_gesture[0].get('gesture_type', 'N/A') if top_gesture else 'N/A'),
        'timestamp': datetime.now().isoformat(),
    }

def get_recent_activity(limit: int = 10) -> list:
    rows = execute_query(
        """SELECT 'gesture' as type, gesture_type as detail,
                  session_id, created_at
           FROM nui_gestures
           UNION ALL
           SELECT 'interaction' as type, interaction_type as detail,
                  session_id, created_at
           FROM nui_interactions
           ORDER BY created_at DESC LIMIT %s""",
        (limit,), fetch=True
    )
    result = []
    for r in (rows or []):
        row = dict(r)
        if row.get('created_at'):
            row['created_at'] = row['created_at'].isoformat()
        result.append(row)
    return result

def get_analytics_data(period: str = '7d') -> dict:
    days = 7
    if period == '30d':
        days = 30
    elif period == '1d':
        days = 1
    since = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    daily = execute_query(
        """SELECT DATE(created_at) as date, COUNT(*) as gestures
           FROM nui_gestures WHERE DATE(created_at) >= %s
           GROUP BY DATE(created_at) ORDER BY date""",
        (since,), fetch=True
    )
    sessions_daily = execute_query(
        """SELECT DATE(started_at) as date, COUNT(*) as sessions
           FROM nui_sessions WHERE DATE(started_at) >= %s
           GROUP BY DATE(started_at) ORDER BY date""",
        (since,), fetch=True
    )
    gesture_dist = execute_query(
        """SELECT gesture_type, COUNT(*) as count
           FROM nui_gestures WHERE DATE(created_at) >= %s
           GROUP BY gesture_type ORDER BY count DESC""",
        (since,), fetch=True
    )
    def serialize(rows):
        result = []
        for r in (rows or []):
            row = dict(r)
            if row.get('date'):
                row['date'] = str(row['date'])
            result.append(row)
        return result
    return {
        'period': period,
        'gesture_timeline': serialize(daily),
        'session_timeline': serialize(sessions_daily),
        'gesture_distribution': serialize(gesture_dist),
    }

def log_error(session_id: str, error_type: str, message: str):
    execute_query(
        "INSERT INTO nui_errors (session_id, error_type, message) VALUES (%s, %s, %s)",
        (session_id, error_type, message)
    )
