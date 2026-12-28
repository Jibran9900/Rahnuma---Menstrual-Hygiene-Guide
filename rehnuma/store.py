"""SQLite storage. Phone numbers are never stored: users are keyed by a salted HMAC.

Unmatched questions are stored WITHOUT any user link, with digits removed,
so they can be used to grow the knowledge base without identifying anyone.
"""
import hashlib
import hmac
import json
import os
import re
import sqlite3
from datetime import date, datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_hash TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    lang TEXT NOT NULL DEFAULT 'ru',
    district TEXT,
    consent INTEGER NOT NULL DEFAULT 0,
    pending_options TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cycles (
    user_hash TEXT NOT NULL,
    start_date TEXT NOT NULL,
    PRIMARY KEY (user_hash, start_date)
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_hash TEXT NOT NULL,
    ts TEXT NOT NULL,
    lang TEXT,
    district TEXT,
    event TEXT NOT NULL,
    entry_id TEXT,
    category TEXT,
    score REAL
);
CREATE TABLE IF NOT EXISTS unmatched (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    lang TEXT,
    district TEXT,
    text TEXT NOT NULL
);
"""


def hash_user(phone: str, salt: str | None = None) -> str:
    salt = salt or os.environ.get("REHNUMA_SALT", "change-me")
    return hmac.new(salt.encode(), phone.encode(), hashlib.sha256).hexdigest()


def scrub(text: str) -> str:
    """Remove digits (phone numbers, CNICs, dates) and trim, before storing free text."""
    return re.sub(r"\d", "#", text)[:200]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # users
    def get_user(self, user_hash: str):
        return self.db.execute("SELECT * FROM users WHERE user_hash=?", (user_hash,)).fetchone()

    def create_user(self, user_hash: str, lang: str):
        self.db.execute("INSERT INTO users (user_hash, state, lang, created_at) VALUES (?, 'awaiting_consent', ?, ?)",
                        (user_hash, lang, _now()))
        self.db.commit()

    def update_user(self, user_hash: str, **fields):
        if "pending_options" in fields and fields["pending_options"] is not None:
            fields["pending_options"] = json.dumps(fields["pending_options"])
        cols = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE users SET {cols} WHERE user_hash=?", (*fields.values(), user_hash))
        self.db.commit()

    def pending_options(self, user) -> list[str]:
        return json.loads(user["pending_options"]) if user["pending_options"] else []

    def delete_user(self, user_hash: str):
        for table in ("users", "cycles", "events"):
            self.db.execute(f"DELETE FROM {table} WHERE user_hash=?", (user_hash,))
        self.db.commit()

    # cycles
    def add_period(self, user_hash: str, start: date):
        self.db.execute("INSERT OR IGNORE INTO cycles (user_hash, start_date) VALUES (?, ?)", (user_hash, start.isoformat()))
        self.db.commit()

    def periods(self, user_hash: str) -> list[date]:
        rows = self.db.execute("SELECT start_date FROM cycles WHERE user_hash=? ORDER BY start_date", (user_hash,))
        return [date.fromisoformat(r["start_date"]) for r in rows]

    # analytics
    def log(self, user, event: str, entry_id=None, category=None, score=None):
        if not user or not user["consent"]:
            return
        self.db.execute(
            "INSERT INTO events (user_hash, ts, lang, district, event, entry_id, category, score) VALUES (?,?,?,?,?,?,?,?)",
            (user["user_hash"], _now(), user["lang"], user["district"], event, entry_id, category, score))
        self.db.commit()

    def log_unmatched(self, user, text: str):
        if not user or not user["consent"]:
            return
        self.db.execute("INSERT INTO unmatched (ts, lang, district, text) VALUES (?,?,?,?)",
                        (_now(), user["lang"], user["district"], scrub(text)))
        self.db.commit()
