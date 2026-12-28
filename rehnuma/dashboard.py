"""Data for the company dashboard (/admin). Built only from what the bot already keeps: coded IDs, the district she
typed, the country of her phone's dialling code, dates and usage counts. No phone numbers, names or messages."""
from __future__ import annotations

import csv
import io
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from .db import DB
from .geo import place

PK = ZoneInfo("Asia/Karachi")
NOT_GIVEN = "Not given"
LANGS = {"ro": "Roman Urdu", "ur": "Urdu", "sd": "Sindhi", "en": "English"}
BACHAT = {"birth": "Birth", "buffer": "Buffer", "school": "School", "pads": "Pads"}
MAX_USERS = 20000
ACTIVITY_DAYS = 90     # the page's longest range


def _pk_date(ts: str | None) -> date | None:
    if not ts:
        return None
    try:
        d = datetime.fromisoformat(ts)
        return (d.astimezone(PK) if d.tzinfo else d).date()
    except ValueError:
        return None


def _stage(u: dict, plan_kind: str, has_periods: bool, today: date) -> str:
    if u.get("role") == "agent":
        return "Community agent"
    if u.get("born"):
        try:
            days = (today - date.fromisoformat(u["born"])).days
        except ValueError:
            days = 999
        return "New mother (first 40 days)" if days <= 42 else "Mother"
    if plan_kind == "birth":
        return "Pregnant"
    return "Tracking periods" if has_periods else "General"


def data(db: DB, today: date | None = None, labels: dict[str, str] | None = None) -> dict:
    """What the dashboard page draws:
    users  - one row per woman who agreed to join (savings 0 and private=True if she chose privacy)
    visits - [user index, days ago, messages] for each day she wrote, last 90 days
    events - [user index, days ago, "answer" | "danger", label] for answers and danger alerts, last 90 days"""
    today = today or datetime.now(PK).date()
    since = today - timedelta(days=ACTIVITY_DAYS - 1)
    plans = {r["uid"]: r["kind"] or "" for r in db.q("SELECT uid, kind FROM plans")}
    periods = {r["uid"] for r in db.q("SELECT DISTINCT uid FROM periods")}
    saved = {r["uid"]: int(r["b"] or 0) for r in db.q(
        "SELECT uid, SUM(CASE WHEN kind='spend' THEN -amount ELSE amount END) AS b FROM demo_ledger GROUP BY uid")}
    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])     # uid -> [active days, messages], all time
    for r in db.q("SELECT uid, COUNT(*) AS d, SUM(msgs) AS m FROM visits GROUP BY uid"):
        totals[r["uid"]] = [int(r["d"]), int(r["m"] or 0)]
    counts: dict[str, Counter] = defaultdict(Counter)
    for r in db.q("SELECT uid, kind, COUNT(*) AS n FROM events WHERE uid!='' GROUP BY uid, kind"):
        counts[r["uid"]][r["kind"]] = int(r["n"])

    users, index = [], {}
    for r in db.q("SELECT uid, lang, district, role, born, private, created, last_seen, country FROM users "
                  "WHERE consent=1 ORDER BY last_seen DESC LIMIT ?", (MAX_USERS,)):
        u = dict(r)
        p, c, plan = place(u["district"]), counts[u["uid"]], plans.get(u["uid"], "")
        joined = _pk_date(u["created"]) or today
        last = _pk_date(u["last_seen"]) or joined
        index[u["uid"]] = len(users)
        users.append({
            "code": u["uid"][:8].upper(),
            "district": u["district"] or NOT_GIVEN,
            "province": p["province"] if p else "",
            "country": u["country"] or "",
            "lang": LANGS.get(u["lang"], u["lang"] or ""),
            "stage": _stage(u, plan, u["uid"] in periods, today),
            "joined": joined.isoformat(),
            "last": max(0, (today - last).days),
            "days": totals[u["uid"]][0],
            "msgs": totals[u["uid"]][1],
            "answers": c["answer"] + c["lesson"] + c["card"],
            "danger": c["danger"] + c["danger_ai"],
            "orders": c["order"],
            "bachat": BACHAT.get(plan, plan.title()),
            "saved": 0 if u["private"] else saved.get(u["uid"], 0),
            "private": bool(u["private"]),
        })

    visits = []
    for r in db.q("SELECT uid, day, msgs FROM visits WHERE day>=?", (since.isoformat(),)):
        if r["uid"] in index:
            visits.append([index[r["uid"]], (today - date.fromisoformat(r["day"])).days, int(r["msgs"] or 0)])
    events = []
    cutoff = datetime.combine(since, datetime.min.time(), PK).isoformat()
    for r in db.q("SELECT uid, kind, topic, ts FROM events WHERE uid!='' AND kind IN ('answer','danger','danger_ai') "
                  "AND ts>=?", (cutoff,)):
        if r["uid"] not in index:
            continue
        d = _pk_date(r["ts"]) or today
        kind = "answer" if r["kind"] == "answer" else "danger"
        label = (labels or {}).get(r["topic"], r["topic"]) if kind == "answer" else r["topic"]
        events.append([index[r["uid"]], max(0, (today - d).days), kind, label])
    return {"generated": datetime.now(PK).strftime("%d %b %Y, %H:%M"), "today": today.isoformat(),
            "users": users, "visits": visits, "events": events}


CSV_COLS = ["code", "district", "province", "country", "lang", "stage", "joined", "last_seen", "active_days", "messages",
            "answers", "danger_alerts", "orders", "bachat", "saved_pkr"]


def users_csv(db: DB, today: date | None = None) -> str:
    today = today or datetime.now(PK).date()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(CSV_COLS)
    for u in data(db, today)["users"]:
        saved = "" if not u["bachat"] else "hidden" if u["private"] else u["saved"]
        w.writerow([u["code"], u["district"], u["province"], u["country"], u["lang"], u["stage"], u["joined"],
                    (today - timedelta(days=u["last"])).isoformat(), u["days"], u["msgs"], u["answers"], u["danger"],
                    u["orders"], u["bachat"], saved])
    return buf.getvalue()
