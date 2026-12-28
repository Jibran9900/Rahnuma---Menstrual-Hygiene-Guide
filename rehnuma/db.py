"""SQLite storage. Holds coded IDs, dates and usage counts: never names, and phone numbers only for the few seconds a
message waits to be answered (inbox). With REHNUMA_DB_KEY set, the whole file is encrypted (SQLCipher)."""
from __future__ import annotations

import json
import logging
import os
import secrets
import sqlite3
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  uid TEXT PRIMARY KEY, lang TEXT DEFAULT 'ro', lang_locked INTEGER DEFAULT 0,
  consent INTEGER DEFAULT 0, district TEXT, adult INTEGER, private INTEGER DEFAULT 0,
  role TEXT DEFAULT 'woman', agent_code TEXT, born TEXT, state TEXT DEFAULT '',
  data TEXT DEFAULT '{}', created TEXT, last_seen TEXT, country TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS visits(uid TEXT, day TEXT, district TEXT, country TEXT, lang TEXT, msgs INTEGER DEFAULT 0,
  PRIMARY KEY(uid, day));
CREATE TABLE IF NOT EXISTS periods(uid TEXT, start TEXT, PRIMARY KEY(uid, start));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, uid TEXT, district TEXT, kind TEXT, topic TEXT, lang TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS unanswered(id INTEGER PRIMARY KEY, uid TEXT, district TEXT, lang TEXT, text TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS plans(uid TEXT PRIMARY KEY, kind TEXT, due TEXT, goal INTEGER, weekly INTEGER, base INTEGER, start TEXT);
CREATE TABLE IF NOT EXISTS bag(uid TEXT, item INTEGER, PRIMARY KEY(uid, item));
CREATE TABLE IF NOT EXISTS wallet_links(uid TEXT PRIMARY KEY, provider TEXT, ref TEXT, linked TEXT);
CREATE TABLE IF NOT EXISTS demo_ledger(id INTEGER PRIMARY KEY, uid TEXT, kind TEXT, amount INTEGER, note TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS topup_codes(code TEXT PRIMARY KEY, uid TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS orders(code TEXT PRIMARY KEY, uid TEXT, district TEXT, product TEXT, qty INTEGER, total INTEGER,
  pay TEXT, status TEXT, ts TEXT, done_by TEXT);
CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY, agent TEXT, district TEXT, product TEXT, packs INTEGER, pay TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS seen(msg_id TEXT PRIMARY KEY, ts TEXT);
CREATE TABLE IF NOT EXISTS attempts(uid TEXT, kind TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS inbox(msg_id TEXT PRIMARY KEY, body TEXT, attempts INTEGER DEFAULT 0, ts TEXT, busy_until TEXT DEFAULT '');
"""

# How long a message counts as "being handled". Longer than the slowest path: voice download and transcription
# plus an AI reply (20 s timeout, one retry) plus sending. A crashed worker's message is retried after this.
INBOX_LEASE_S = 600


def _later(seconds: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat(timespec="seconds")


USER_FIELDS = ("lang", "lang_locked", "consent", "district", "adult", "private", "role", "agent_code", "born",
               "state", "data", "created", "last_seen", "country")


log = logging.getLogger("rehnuma.db")
PLAIN_HEADER = b"SQLite format 3\x00"


def _cipher():
    try:
        import sqlcipher3.dbapi2 as cipher  # pip install sqlcipher3-binary
    except ImportError as e:
        raise RuntimeError("REHNUMA_DB_KEY is set but sqlcipher3-binary is not installed (see requirements.txt)") from e
    return cipher


def _pragma_key(key: str) -> str:
    return "PRAGMA key = '" + key.replace("'", "''") + "'"


def encrypt_existing(path: str, key: str) -> bool:
    """Turn a plain SQLite file into an encrypted one, in place. Returns True if it did."""
    p = Path(path)
    if not p.exists() or p.stat().st_size == 0 or p.read_bytes()[:16] != PLAIN_HEADER:
        return False
    cipher = _cipher()
    tmp = p.with_name(p.name + ".encrypting")
    if tmp.exists():
        tmp.unlink()
    con = cipher.connect(str(p))
    con.execute(f"ATTACH DATABASE ? AS enc KEY ?", (str(tmp), key))
    con.execute("SELECT sqlcipher_export('enc')")
    con.execute("DETACH DATABASE enc")
    con.close()
    check = cipher.connect(str(tmp))
    check.execute(_pragma_key(key))
    check.execute("SELECT count(*) FROM sqlite_master").fetchone()
    check.close()
    os.replace(tmp, p)
    log.warning("encrypted the existing database at %s", path)
    return True


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DB:
    def __init__(self, path: str = ":memory:", key: str = ""):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.encrypted = bool(key)
        self.lock = threading.RLock()
        if key:
            cipher = _cipher()
            if path != ":memory:":
                encrypt_existing(path, key)
            self.con = cipher.connect(path, check_same_thread=False)
            self.con.execute(_pragma_key(key))
            self.con.row_factory = cipher.Row
        else:
            self.con = sqlite3.connect(path, check_same_thread=False)
            self.con.row_factory = sqlite3.Row
        with self.lock:
            self.con.executescript(SCHEMA)
            cols = {r[1] for r in self.con.execute("PRAGMA table_info(inbox)").fetchall()}
            if "busy_until" not in cols:  # databases made before 2.4.0
                self.con.execute("ALTER TABLE inbox ADD COLUMN busy_until TEXT DEFAULT ''")
            cols = {r[1] for r in self.con.execute("PRAGMA table_info(users)").fetchall()}
            if "country" not in cols:  # databases made before 2.6.0
                self.con.execute("ALTER TABLE users ADD COLUMN country TEXT DEFAULT ''")
            self.con.commit()

    def q(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self.lock:
            return self.con.execute(sql, args).fetchall()

    def x(self, sql: str, args: tuple = ()) -> int:
        with self.lock:
            cur = self.con.execute(sql, args)
            self.con.commit()
            return cur.lastrowid

    # users
    def get_user(self, uid: str) -> dict | None:
        rows = self.q("SELECT * FROM users WHERE uid=?", (uid,))
        if not rows:
            return None
        u = dict(rows[0])
        u["data"] = json.loads(u.get("data") or "{}")
        return u

    def new_user(self, uid: str, lang: str = "ro", country: str = "") -> dict:
        u = {"uid": uid, "lang": lang, "lang_locked": 0, "consent": 0, "district": None, "adult": None, "private": 0,
             "role": "woman", "agent_code": None, "born": None, "state": "", "data": {}, "created": now_iso(),
             "last_seen": now_iso(), "country": country}
        self.save_user(u)
        return u

    def save_user(self, u: dict) -> None:
        vals = [json.dumps(u.get("data") or {}, ensure_ascii=False) if f == "data" else u.get(f) for f in USER_FIELDS]
        cols = ",".join(USER_FIELDS)
        marks = ",".join("?" for _ in USER_FIELDS)
        updates = ",".join(f"{f}=excluded.{f}" for f in USER_FIELDS)
        self.x(f"INSERT INTO users(uid,{cols}) VALUES(?,{marks}) ON CONFLICT(uid) DO UPDATE SET {updates}",
               (u["uid"], *vals))

    def delete_user(self, uid: str) -> None:
        """DELETE: erase everything linked to her code. Agents' sales records are theirs and stay."""
        with self.lock:
            for table in ("users", "periods", "events", "unanswered", "plans", "bag", "wallet_links", "demo_ledger",
                          "topup_codes", "orders", "attempts", "visits"):
                self.con.execute(f"DELETE FROM {table} WHERE uid=?", (uid,))
            self.con.commit()

    # usage, kept anonymous
    def add_event(self, uid: str, district: str | None, kind: str, topic: str = "", lang: str = "") -> None:
        self.x("INSERT INTO events(uid,district,kind,topic,lang,ts) VALUES(?,?,?,?,?,?)",
               (uid, district, kind, topic, lang, now_iso()))

    def add_visit(self, uid: str, day: str, district: str | None, country: str, lang: str) -> None:
        """One row per woman per day (Pakistan time) she writes, with how many messages: the dashboard's logins."""
        self.x("INSERT INTO visits(uid,day,district,country,lang,msgs) VALUES(?,?,?,?,?,1) ON CONFLICT(uid,day) "
               "DO UPDATE SET msgs=msgs+1, district=excluded.district, lang=excluded.lang", (uid, day, district, country, lang))

    def add_unanswered(self, uid: str, district: str | None, lang: str, text: str) -> None:
        self.x("INSERT INTO unanswered(uid,district,lang,text,ts) VALUES(?,?,?,?,?)", (uid, district, lang, text, now_iso()))

    # period log
    def add_period(self, uid: str, start: date) -> None:
        self.x("INSERT OR IGNORE INTO periods(uid,start) VALUES(?,?)", (uid, start.isoformat()))

    def periods(self, uid: str) -> list[date]:
        return [date.fromisoformat(r["start"]) for r in self.q("SELECT start FROM periods WHERE uid=? ORDER BY start", (uid,))]

    # savings plan
    def get_plan(self, uid: str) -> dict | None:
        rows = self.q("SELECT * FROM plans WHERE uid=?", (uid,))
        return dict(rows[0]) if rows else None

    def set_plan(self, uid: str, kind: str, goal: int, due: str | None = None, weekly: int = 0, base: int = 0,
                 start: str = "") -> None:
        self.x("INSERT OR REPLACE INTO plans(uid,kind,due,goal,weekly,base,start) VALUES(?,?,?,?,?,?,?)",
               (uid, kind, due, goal, weekly, base, start))

    # hospital bag
    def bag(self, uid: str) -> set[int]:
        return {r["item"] for r in self.q("SELECT item FROM bag WHERE uid=?", (uid,))}

    def toggle_bag(self, uid: str, item: int) -> bool:
        if item in self.bag(uid):
            self.x("DELETE FROM bag WHERE uid=? AND item=?", (uid, item))
            return False
        self.x("INSERT INTO bag(uid,item) VALUES(?,?)", (uid, item))
        return True

    # family top up codes
    def topup_code(self, uid: str, make) -> str:
        rows = self.q("SELECT code FROM topup_codes WHERE uid=?", (uid,))
        if rows:
            return rows[0]["code"]
        code = self._fresh_code("topup_codes", make)
        self.x("INSERT INTO topup_codes(code,uid) VALUES(?,?)", (code, uid))
        return code

    def _fresh_code(self, table: str, make) -> str:
        """A code not used yet in table. Never loops forever: after 50 clashes, digits are added until one is free."""
        for _ in range(50):
            code = make()
            if not self.q(f"SELECT 1 FROM {table} WHERE code=?", (code,)):
                return code
        extra = 2
        while True:
            code = make() + "".join(secrets.choice("0123456789") for _ in range(extra))
            if not self.q(f"SELECT 1 FROM {table} WHERE code=?", (code,)):
                return code
            extra += 1

    # wrong code guesses (agent codes, top up codes), limited per person
    def failed_attempts(self, uid: str, kind: str, hours: int = 24) -> int:
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
        return int(self.q("SELECT COUNT(*) AS n FROM attempts WHERE uid=? AND kind=? AND ts>=?", (uid, kind, cutoff))[0]["n"])

    def add_failed_attempt(self, uid: str, kind: str) -> None:
        with self.lock:
            cutoff = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(timespec="seconds")
            self.con.execute("DELETE FROM attempts WHERE ts<?", (cutoff,))
            self.con.execute("INSERT INTO attempts(uid,kind,ts) VALUES(?,?,?)", (uid, kind, now_iso()))
            self.con.commit()

    def topup_owner(self, code: str) -> str | None:
        rows = self.q("SELECT uid FROM topup_codes WHERE code=?", (code.upper(),))
        return rows[0]["uid"] if rows else None

    # orders, collected from her community agent with a code
    def new_order(self, make, uid: str, district: str | None, product: str, qty: int, total: int, pay: str) -> str:
        code = self._fresh_code("orders", make)
        self.x("INSERT INTO orders(code,uid,district,product,qty,total,pay,status,ts) VALUES(?,?,?,?,?,?,?,?,?)",
               (code, uid, district, product, qty, total, pay, "open", now_iso()))
        return code

    def open_orders(self, district: str) -> list[dict]:
        return [dict(r) for r in self.q("SELECT * FROM orders WHERE status='open' AND lower(district)=lower(?) ORDER BY ts",
                                         (district,))]

    def close_order(self, code: str, district: str, agent: str) -> bool:
        with self.lock:
            cur = self.con.execute("UPDATE orders SET status='delivered', done_by=? WHERE code=? AND status='open' "
                                   "AND lower(district)=lower(?)", (agent, code.upper(), district))
            self.con.commit()
            return cur.rowcount > 0

    # agent sales ledger
    def add_sales(self, agent: str, district: str | None, items: list[tuple[str, int]], pay: str) -> None:
        ts = now_iso()
        for product, packs in items:
            self.x("INSERT INTO sales(agent,district,product,packs,pay,ts) VALUES(?,?,?,?,?,?)",
                   (agent, district, product, packs, pay, ts))

    def sales_since(self, agent: str, since: datetime) -> dict[str, int]:
        out: dict[str, int] = {}
        for r in self.q("SELECT product, SUM(packs) AS n FROM sales WHERE agent=? AND ts>=? GROUP BY product",
                        (agent, since.isoformat(timespec="seconds"))):
            out[r["product"]] = int(r["n"] or 0)
        return out

    # demo wallet
    def link_wallet(self, uid: str, provider: str, ref: str) -> None:
        self.x("INSERT OR REPLACE INTO wallet_links(uid,provider,ref,linked) VALUES(?,?,?,?)", (uid, provider, ref, now_iso()))

    def wallet_link(self, uid: str) -> dict | None:
        rows = self.q("SELECT * FROM wallet_links WHERE uid=?", (uid,))
        return dict(rows[0]) if rows else None

    def ledger_add(self, uid: str, kind: str, amount: int, note: str = "") -> None:
        self.x("INSERT INTO demo_ledger(uid,kind,amount,note,ts) VALUES(?,?,?,?,?)", (uid, kind, amount, note, now_iso()))

    def ledger_balance(self, uid: str) -> int:
        rows = self.q("SELECT COALESCE(SUM(CASE WHEN kind='spend' THEN -amount ELSE amount END),0) AS b "
                      "FROM demo_ledger WHERE uid=?", (uid,))
        return int(rows[0]["b"])

    def ledger(self, uid: str, n: int = 8) -> list[dict]:
        return [dict(r) for r in self.q("SELECT * FROM demo_ledger WHERE uid=? ORDER BY id DESC LIMIT ?", (uid, n))]

    # inbox: a message is kept here until it has been answered, so a crash or restart does not lose it
    def enqueue(self, msg_id: str, body: dict) -> bool:
        """Save an incoming message. False if it was seen before (Meta sends some messages twice)."""
        if msg_id and not self.first_time(msg_id):
            return False
        mid = msg_id or "local-" + secrets.token_hex(8)
        # Marked as being handled straight away: the background task that answers it holds it for INBOX_LEASE_S.
        self.x("INSERT OR REPLACE INTO inbox(msg_id,body,attempts,ts,busy_until) VALUES(?,?,0,?,?)",
               (mid, json.dumps(body, ensure_ascii=False), now_iso(), _later(INBOX_LEASE_S)))
        body["_inbox"] = mid
        return True

    def inbox_done(self, mid: str) -> None:
        self.x("DELETE FROM inbox WHERE msg_id=?", (mid,))

    def inbox_failed(self, mid: str, max_attempts: int = 3) -> bool:
        """Count a failed try. True if the message is given up on (and removed)."""
        with self.lock:
            self.con.execute("UPDATE inbox SET attempts=attempts+1, busy_until='' WHERE msg_id=?", (mid,))
            row = self.con.execute("SELECT attempts FROM inbox WHERE msg_id=?", (mid,)).fetchone()
            gave_up = bool(row) and row[0] >= max_attempts
            if gave_up:
                self.con.execute("DELETE FROM inbox WHERE msg_id=?", (mid,))
            self.con.commit()
            return gave_up

    def inbox_waiting(self, older_than_s: int = 60) -> list[dict]:
        """Messages left behind by a crash, restart or failure, each claimed for INBOX_LEASE_S before it is returned.
        A message still being handled (a long voice note plus an AI reply) is skipped, so it is never answered twice."""
        cutoff = (datetime.now(timezone.utc) - timedelta(seconds=older_than_s)).isoformat(timespec="seconds")
        now, out = now_iso(), []
        with self.lock:
            rows = self.con.execute("SELECT msg_id, body FROM inbox WHERE ts<=? AND (busy_until IS NULL OR busy_until<=?) "
                                    "ORDER BY ts", (cutoff, now)).fetchall()
            for r in rows:
                cur = self.con.execute("UPDATE inbox SET busy_until=? WHERE msg_id=? AND (busy_until IS NULL OR busy_until<=?)",
                                       (_later(INBOX_LEASE_S), r["msg_id"], now))
                if cur.rowcount == 1:
                    body = json.loads(r["body"])
                    body["_inbox"] = r["msg_id"]
                    out.append(body)
            self.con.commit()
        return out

    def inbox_oldest_age(self) -> int:
        """Age of the oldest message that is waiting and not being handled right now (for /health)."""
        rows = self.q("SELECT MIN(ts) AS t FROM inbox WHERE busy_until IS NULL OR busy_until<=?", (now_iso(),))
        if not rows or not rows[0]["t"]:
            return 0
        return int((datetime.now(timezone.utc) - datetime.fromisoformat(rows[0]["t"])).total_seconds())

    # automatic deletion
    def purge(self, days: int) -> int:
        """Erase women who have not written for `days` days, and usage records older than that. Returns how many women."""
        if days <= 0:
            return 0
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
        old = [r["uid"] for r in self.q("SELECT uid FROM users WHERE last_seen<?", (cutoff,))]
        for uid in old:
            self.delete_user(uid)
        with self.lock:
            for table in ("events", "unanswered"):
                self.con.execute(f"DELETE FROM {table} WHERE ts<?", (cutoff,))
            self.con.execute("DELETE FROM visits WHERE day<?", (cutoff[:10],))
            self.con.execute("DELETE FROM orders WHERE status!='open' AND ts<?", (cutoff,))
            self.con.commit()
        return len(old)

    def ping(self) -> bool:
        try:
            return self.q("SELECT 1 AS ok")[0]["ok"] == 1
        except Exception:
            return False

    # Meta retries webhooks; process each message once
    def first_time(self, msg_id: str) -> bool:
        if not msg_id:
            return True
        with self.lock:
            cur = self.con.execute("INSERT OR IGNORE INTO seen(msg_id,ts) VALUES(?,?)", (msg_id, now_iso()))
            cutoff = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(timespec="seconds")
            self.con.execute("DELETE FROM seen WHERE ts<?", (cutoff,))
            self.con.commit()
            return cur.rowcount > 0
