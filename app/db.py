"""SQLite storage. Every query that touches user data filters by user_id."""
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT,
  google_sub TEXT UNIQUE,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS profiles (
  user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  data TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS plans (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  status TEXT NOT NULL,            -- generating | ready | referred | failed
  data TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meal_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  plan_id INTEGER NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  day INTEGER NOT NULL,
  meal TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('eaten', 'skipped')),
  logged_at TEXT NOT NULL,
  UNIQUE (plan_id, day, meal)
);
CREATE TABLE IF NOT EXISTS weights (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date TEXT NOT NULL,
  kg REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS login_failures (
  key TEXT NOT NULL,
  ts REAL NOT NULL
);
"""


def db_path() -> str:
    return os.getenv("SAFEPLATE_DB", str(ROOT / "safeplate.db"))


def conn() -> sqlite3.Connection:
    path = db_path()
    c = getattr(_local, "conn", None)
    if c is None or getattr(_local, "path", None) != path:
        c = sqlite3.connect(path, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        c.executescript(SCHEMA)
        _local.conn, _local.path = c, path
    return c


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ users

def create_user(email, password_hash=None, google_sub=None) -> int:
    c = conn()
    cur = c.execute("INSERT INTO users (email, password_hash, google_sub, created_at) VALUES (?, ?, ?, ?)",
                    (email.lower(), password_hash, google_sub, now()))
    c.commit()
    return cur.lastrowid


def user_by_email(email):
    return conn().execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()


def user_by_id(uid):
    return conn().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


def user_by_google(sub):
    return conn().execute("SELECT * FROM users WHERE google_sub = ?", (sub,)).fetchone()


def link_google(uid, sub):
    c = conn()
    c.execute("UPDATE users SET google_sub = ? WHERE id = ?", (sub, uid))
    c.commit()


def delete_user(uid):
    """Delete the account and all of its data."""
    c = conn()
    for t in ("meal_logs", "weights", "plans", "profiles"):
        c.execute(f"DELETE FROM {t} WHERE user_id = ?", (uid,))
    c.execute("DELETE FROM users WHERE id = ?", (uid,))
    c.commit()


# --------------------------------------------------------------- profiles

def save_profile(uid, data: dict):
    c = conn()
    c.execute("INSERT INTO profiles (user_id, data, updated_at) VALUES (?, ?, ?) "
              "ON CONFLICT(user_id) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at",
              (uid, json.dumps(data), now()))
    c.commit()


def get_profile(uid):
    r = conn().execute("SELECT data FROM profiles WHERE user_id = ?", (uid,)).fetchone()
    return json.loads(r["data"]) if r else None


# ------------------------------------------------------------------ plans

def create_plan(uid) -> int:
    c = conn()
    cur = c.execute("INSERT INTO plans (user_id, status, data, created_at) VALUES (?, 'generating', NULL, ?)",
                    (uid, now()))
    c.commit()
    return cur.lastrowid


def finish_plan(uid, plan_id, status, data):
    c = conn()
    c.execute("UPDATE plans SET status = ?, data = ? WHERE id = ? AND user_id = ?",
              (status, json.dumps(data), plan_id, uid))
    c.commit()


def get_plan(uid, plan_id):
    r = conn().execute("SELECT * FROM plans WHERE id = ? AND user_id = ?", (plan_id, uid)).fetchone()
    if not r:
        return None
    return {"id": r["id"], "status": r["status"], "created_at": r["created_at"],
            "data": json.loads(r["data"]) if r["data"] else None}


def latest_plan(uid):
    r = conn().execute("SELECT id FROM plans WHERE user_id = ? ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
    return get_plan(uid, r["id"]) if r else None


# --------------------------------------------------------------- tracking

def log_meal(uid, plan_id, day, meal, status) -> bool:
    if not get_plan(uid, plan_id):
        return False
    c = conn()
    c.execute("INSERT INTO meal_logs (user_id, plan_id, day, meal, status, logged_at) VALUES (?, ?, ?, ?, ?, ?) "
              "ON CONFLICT(plan_id, day, meal) DO UPDATE SET status = excluded.status, logged_at = excluded.logged_at",
              (uid, plan_id, day, meal, status, now()))
    c.commit()
    return True


def meal_logs(uid, plan_id):
    rows = conn().execute("SELECT day, meal, status FROM meal_logs WHERE user_id = ? AND plan_id = ?",
                          (uid, plan_id)).fetchall()
    return {(r["day"], r["meal"]): r["status"] for r in rows}


def add_weight(uid, date, kg):
    c = conn()
    c.execute("INSERT INTO weights (user_id, date, kg) VALUES (?, ?, ?)", (uid, date, kg))
    c.commit()


def weights(uid):
    return [dict(r) for r in conn().execute("SELECT date, kg FROM weights WHERE user_id = ? ORDER BY date, id",
                                            (uid,)).fetchall()]


# ------------------------------------------------------- login throttling

def record_failure(key, ts):
    c = conn()
    c.execute("INSERT INTO login_failures (key, ts) VALUES (?, ?)", (key, ts))
    c.commit()


def failures_since(key, since):
    return conn().execute("SELECT COUNT(*) FROM login_failures WHERE key = ? AND ts > ?", (key, since)).fetchone()[0]


def clear_failures(key):
    c = conn()
    c.execute("DELETE FROM login_failures WHERE key = ?", (key,))
    c.commit()
