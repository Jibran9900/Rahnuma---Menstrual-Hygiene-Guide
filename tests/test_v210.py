"""Version 2.1.0: stricter answers, privacy (no message text, encryption, automatic deletion), reliability
(no lost messages, per person limit, voice note size limit, health check and alerts)."""
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from rehnuma.alerts import Alerter
from rehnuma.app import create_app
from rehnuma.config import Settings
from rehnuma.db import DB, PLAIN_HEADER
from rehnuma.replies import Inbound
from rehnuma.whatsapp import WhatsApp

from conftest import PHONE, Chat

KEY = "k" * 40


# ---------- stricter answers ----------
@pytest.mark.parametrize("text", ["ungli mein dard hai", "daant mein dard", "sar mein dard hai", "ghutne mein dard"])
def test_generic_word_alone_does_not_pick_an_answer(kb, text):
    status, _, _ = kb.decide(text)
    assert status == "none"


@pytest.mark.parametrize("text,eid", [("period mein dard", "p_pain"), ("pad kitni dair baad badloon", "p_pad_change"),
                                      ("hamal mein kya khaoon", "g_food"), ("doodh kam aata hai", "a_breastfeed")])
def test_clear_questions_still_answered(kb, text, eid):
    status, entries, _ = kb.decide(text)
    assert status == "sure" and entries[0].id == eid


def test_unsure_asks_which_topic(chat, engine, monkeypatch):
    chat.join()
    e = engine.kb.by_id["p_pain"]
    monkeypatch.setattr(engine.kb, "decide", lambda text: ("ask", [e], 0.38))
    out = chat.say("period ka kuch masla")
    assert "samajh nahi saki" in out
    ids = [i for i, _ in chat.options()]
    assert ids == ["kb:p_pain", "kb:none"]
    assert "garam" in chat.tap("kb:p_pain").lower() or "dard" in chat.last[0].body.lower()


def test_none_of_these_saves_keywords_only(chat, engine, monkeypatch):
    chat.join()
    e = engine.kb.by_id["p_pain"]
    monkeypatch.setattr(engine.kb, "decide", lambda text: ("ask", [e], 0.38))
    chat.say("Ayesha Karachi period ka masla")
    assert "jawab abhi mere paas nahi" in chat.tap("kb:none")
    saved = engine.db.q("SELECT text FROM unanswered")[0]["text"]
    assert "ayesha" not in saved.lower() and "karachi" not in saved.lower() and "period" in saved


def test_unanswered_never_stores_her_sentence(chat, engine):
    chat.join()
    chat.say("meri behen Fatima ko ungli mein dard hai 03001234567")
    saved = " ".join(r["text"] for r in engine.db.q("SELECT text FROM unanswered"))
    assert "fatima" not in saved.lower() and "0300" not in saved and "behen" not in saved


# ---------- privacy ----------
def test_database_file_is_encrypted(tmp_path):
    p = tmp_path / "r.db"
    db = DB(str(p), KEY)
    db.new_user("woman-code-7f3a9c")
    db.add_period("woman-code-7f3a9c", datetime(2026, 11, 1).date())
    db.con.close()
    raw = p.read_bytes()
    assert raw[:16] != PLAIN_HEADER and b"woman-code-7f3a9c" not in raw
    assert DB(str(p), KEY).get_user("woman-code-7f3a9c")["uid"] == "woman-code-7f3a9c"
    with pytest.raises(Exception):
        DB(str(p), "wrong" * 8).get_user("woman-code-7f3a9c")


def test_existing_plain_database_is_encrypted_on_start(tmp_path):
    p = tmp_path / "r.db"
    plain = DB(str(p))
    plain.new_user("u1")
    plain.con.close()
    assert p.read_bytes()[:16] == PLAIN_HEADER
    db = DB(str(p), KEY)
    assert db.get_user("u1") is not None and p.read_bytes()[:16] != PLAIN_HEADER


def test_automatic_deletion(engine):
    db = engine.db
    old = (datetime.now(timezone.utc) - timedelta(days=400)).isoformat(timespec="seconds")
    u = db.new_user("old")
    u["last_seen"] = old
    db.save_user(u)
    db.add_period("old", datetime(2025, 1, 1).date())
    db.new_user("recent")
    db.x("INSERT INTO events(uid,kind,ts) VALUES('recent','answer',?)", (old,))
    assert db.purge(365) == 1
    assert db.get_user("old") is None and db.periods("old") == [] and db.get_user("recent") is not None
    assert db.q("SELECT COUNT(*) AS n FROM events")[0]["n"] == 0


@pytest.mark.parametrize("word", ["MITAO", "data mitao", "مٹاؤ", "delete my data"])
def test_one_word_delete(chat, word):
    chat.join()
    chat.say(word)
    assert "del:yes" in [i for i, _ in chat.options()]


def test_production_needs_db_key():
    base = {"WHATSAPP_TOKEN": "t", "WHATSAPP_PHONE_NUMBER_ID": "1", "WHATSAPP_APP_SECRET": "s",
            "WHATSAPP_VERIFY_TOKEN": "v", "REHNUMA_SALT": "x" * 48}
    assert any("REHNUMA_DB_KEY" in p for p in Settings.from_env(base).problems())
    assert Settings.from_env({**base, "REHNUMA_ALLOW_PLAIN_DB": "1"}).problems() == []


# ---------- per person limit ----------
def test_flooding_is_limited_but_danger_signs_still_answered(engine):
    engine.s.rate_per_minute = 3
    c = Chat(engine)
    c.join()
    assert "Thori der" in c.say("MENU")
    assert c.say("MENU") == ""
    assert "1122" in c.say("pregnant hoon aur khoon aa raha hai")
    other = Chat(engine, "923005550000")
    assert "Rehnuma" in other.say("salam")


# ---------- app: inbox, retries, health, alerts ----------
SECRET = "app-secret"


class Sender:
    def __init__(self, fail_times=0):
        self.sent, self.fail_times = [], fail_times

    def send(self, to, reply):
        self.sent.append((to, reply))
        return True

    def download_media(self, media_id):
        return None


def make_app(tmp_path, sender, alerter=None):
    s = Settings.from_env({"WHATSAPP_TOKEN": "t", "WHATSAPP_PHONE_NUMBER_ID": "1", "WHATSAPP_APP_SECRET": SECRET,
                           "WHATSAPP_VERIFY_TOKEN": "v", "REHNUMA_SALT": "x" * 48, "REHNUMA_DB": str(tmp_path / "r.db"),
                           "REHNUMA_APPROVED_ONLY": "0", "REHNUMA_ALLOW_UNREVIEWED": "1", "REHNUMA_DB_KEY": KEY})
    return create_app(s, sender=sender, alerter=alerter or Alerter(), background_worker=False)


def post(client, msg_id, text):
    body = {"entry": [{"changes": [{"value": {"messages": [{"from": PHONE, "id": msg_id, "type": "text",
                                                             "text": {"body": text}}]}}]}]}
    raw = json.dumps(body).encode()
    sig = "sha256=" + hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    return client.post("/webhook", content=raw, headers={"x-hub-signature-256": sig, "content-type": "application/json"})


def test_message_is_kept_until_answered_and_retried_after_a_crash(tmp_path, monkeypatch):
    sender = Sender()
    app = make_app(tmp_path, sender)
    engine = app.state.engine
    real = engine.handle
    calls = {"n": 0}

    def crash_once(phone, msg):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("server crashed")
        return real(phone, msg)

    monkeypatch.setattr(engine, "handle", crash_once)
    client = TestClient(app)
    assert post(client, "wamid.1", "salam").status_code == 200
    assert sender.sent == [] and app.state.db.q("SELECT COUNT(*) AS n FROM inbox")[0]["n"] == 1
    app.state.db.x("UPDATE inbox SET ts=?", ((datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(),))
    assert app.state.retry_waiting() == 1
    assert sender.sent and app.state.db.q("SELECT COUNT(*) AS n FROM inbox")[0]["n"] == 0
    assert any("message failed" in a for a in app.state.alerts.sent)
    assert post(client, "wamid.1", "salam").status_code == 200 and len(sender.sent) == 1  # duplicate ignored


def test_message_dropped_after_three_failures(tmp_path, monkeypatch):
    app = make_app(tmp_path, Sender())
    monkeypatch.setattr(app.state.engine, "handle", lambda p, m: (_ for _ in ()).throw(RuntimeError("bug")))
    client = TestClient(app)
    post(client, "wamid.2", "salam")
    db = app.state.db
    for _ in range(2):
        db.x("UPDATE inbox SET ts=?", ((datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(),))
        app.state.retry_waiting()
    assert db.q("SELECT COUNT(*) AS n FROM inbox")[0]["n"] == 0


def test_health_reports_stuck_messages(tmp_path):
    app = make_app(tmp_path, Sender())
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["encrypted"] is True and r.json()["db"] is True
    app.state.db.x("INSERT INTO inbox(msg_id,body,attempts,ts) VALUES('x','{}',0,?)",
                   ((datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(timespec="seconds"),))
    r = client.get("/health")
    assert r.status_code == 503 and r.json()["oldest_waiting_s"] >= 300
    assert any("health check failing" in a for a in app.state.alerts.sent)


def test_alerts_are_throttled_and_carry_no_personal_data():
    posted = []
    client = httpx.Client(transport=httpx.MockTransport(lambda req: posted.append(json.loads(req.content)) or httpx.Response(200)))
    now = [1000.0]
    a = Alerter("https://hooks.example/x", client=client, clock=lambda: now[0])
    assert a.alert("WhatsApp send failed") and not a.alert("WhatsApp send failed")
    now[0] += 601
    assert a.alert("WhatsApp send failed")
    assert len(posted) == 2 and "Rehnuma alert" in posted[0]["text"]


# ---------- voice note size limit ----------
def voice_client(file_size, body_size):
    def handler(req):
        if req.url.path.endswith("/media1"):
            return httpx.Response(200, json={"url": "https://cdn.example/v.ogg", "file_size": file_size})
        return httpx.Response(200, content=b"x" * body_size)
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_voice_note_size_limit():
    s = Settings.from_env({"REHNUMA_DEV": "1", "REHNUMA_VOICE_MAX_MB": "1"})
    assert WhatsApp(s, voice_client(1000, 1000)).download_media("media1") == b"x" * 1000
    assert WhatsApp(s, voice_client(5 * 1024 * 1024, 10)).download_media("media1") is None
    assert WhatsApp(s, voice_client(0, 2 * 1024 * 1024)).download_media("media1") is None  # size not told, still capped
