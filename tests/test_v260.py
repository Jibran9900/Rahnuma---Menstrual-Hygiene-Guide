"""2.6.0: country and daily activity for the company dashboard, served at /admin behind a password."""
import base64
import json
import sqlite3
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from rehnuma import dashboard
from rehnuma.app import create_app
from rehnuma.config import PKG_DIR, Settings
from rehnuma.db import DB
from rehnuma.geo import PLACES, country_of, place
from tests.conftest import TODAY, Chat
from tests.test_app import FakeSender

TOKEN = "dashboard-password-0123456789abcdef"


# where she writes from
@pytest.mark.parametrize("phone,iso", [
    ("923001234567", "PK"), ("03001234567", "PK"), ("+92 300 1234567", "PK"), ("00971501234567", "AE"),
    ("966501234567", "SA"), ("447700900123", "GB"), ("14165550123", "CA"), ("12125550123", "US"),
    ("97455123456", "QA"), ("999", ""), ("", "")])
def test_country_from_dialling_code(phone, iso):
    assert country_of(phone) == iso


def test_places_have_a_province_and_sit_in_pakistan():
    assert place("Karachi") == {"lat": 24.86, "lon": 67.01, "province": "Sindh"}
    assert place("Somewhere") is None and place(None) is None
    for name, (lat, lon, _) in PLACES.items():
        assert 23.5 < lat < 37.1 and 60.8 < lon < 77.9, name


def test_join_keeps_country_and_district_not_number(engine):
    c = Chat(engine, phone="971501234567")
    c.join("Dubai")
    u = engine.db.get_user(engine.uid("971501234567"))
    assert u["country"] == "AE" and u["district"] == "Dubai"
    dump = "\n".join(engine.db.con.iterdump())
    assert "971501234567" not in dump and "501234567" not in dump


def test_new_cities_are_recognised(chat, engine):
    chat.join("gujranwala")
    assert engine.db.get_user(engine.uid(chat.phone))["district"] == "Gujranwala"


# daily activity
def test_one_visit_row_per_day_counting_messages(chat, engine):
    chat.join("Thatta")
    chat.say("menu")
    rows = engine.db.q("SELECT * FROM visits")
    assert len(rows) == 1
    v = rows[0]
    assert v["day"] == TODAY.isoformat() and v["msgs"] == 2 and v["country"] == "PK" and v["district"] == "Thatta"


def test_no_visit_before_she_agrees(engine):
    c = Chat(engine)
    c.say("salam")
    assert engine.db.q("SELECT * FROM visits") == []


def test_delete_and_purge_erase_visits(chat, engine):
    chat.join()
    chat.say("DELETE")
    if engine.db.get_user(engine.uid(chat.phone)):   # asks to confirm
        chat.tap("del:yes") if any(o[0] == "del:yes" for o in chat.options(nav=True)) else chat.say("1")
    assert engine.db.get_user(engine.uid(chat.phone)) is None
    assert engine.db.q("SELECT * FROM visits") == []
    db = DB(":memory:")
    db.add_visit("u1", "2020-01-01", "Karachi", "PK", "ro")
    db.add_visit("u2", date.today().isoformat(), "Karachi", "PK", "ro")
    db.purge(30)
    assert [r["uid"] for r in db.q("SELECT uid FROM visits")] == ["u2"]


def test_old_database_gets_country_column(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE users(uid TEXT PRIMARY KEY, lang TEXT DEFAULT 'ro', lang_locked INTEGER DEFAULT 0, "
                "consent INTEGER DEFAULT 0, district TEXT, adult INTEGER, private INTEGER DEFAULT 0, role TEXT DEFAULT 'woman', "
                "agent_code TEXT, born TEXT, state TEXT DEFAULT '', data TEXT DEFAULT '{}', created TEXT, last_seen TEXT)")
    con.execute("INSERT INTO users(uid, consent) VALUES('old', 1)")
    con.commit()
    con.close()
    db = DB(str(path))
    assert db.get_user("old")["country"] in ("", None)
    db.save_user({**db.get_user("old"), "country": "PK"})
    assert db.get_user("old")["country"] == "PK"


# dashboard data
def _active(engine, phone, district, days_ago=0):
    c = Chat(engine, phone=phone)
    c.join(district)
    return c


def test_dashboard_data_shape_and_privacy(engine):
    a = _active(engine, "923001111111", "Karachi")
    a.say("mahwari mein dard")
    b = _active(engine, "971502222222", "Hyderabad")
    engine.db.x("UPDATE users SET private=1 WHERE uid=?", (engine.uid("971502222222"),))
    Chat(engine, phone="923003333333").say("salam")          # did not agree yet: left out
    d = dashboard.data(engine.db, TODAY, labels={})
    assert len(d["users"]) == 2
    byd = {u["district"]: u for u in d["users"]}
    k = byd["Karachi"]
    assert k["province"] == "Sindh" and k["country"] == "PK" and k["days"] == 1 and k["msgs"] == 2 and k["last"] == 0
    assert len(k["code"]) == 8 and k["joined"]
    assert byd["Hyderabad"]["private"] is True and byd["Hyderabad"]["saved"] == 0
    assert all(len(v) == 3 and v[1] == 0 for v in d["visits"])
    text = json.dumps(d)
    for secret in ("923001111111", "971502222222", engine.uid("923001111111"), "dard"):
        assert secret not in text


def test_dashboard_events_are_answers_and_danger(engine):
    c = _active(engine, "923004444444", "Badin")
    c.say("bohat zyada khoon beh raha hai delivery ke baad")
    d = dashboard.data(engine.db, TODAY)
    assert any(e[2] == "danger" for e in d["events"])
    assert d["users"][0]["danger"] >= 1


def test_visits_older_than_90_days_left_out_of_page():
    db = DB(":memory:")
    db.new_user("u" * 32, "ro", "PK")
    db.x("UPDATE users SET consent=1, district='Sukkur'")
    db.add_visit("u" * 32, (TODAY - timedelta(days=120)).isoformat(), "Sukkur", "PK", "ro")
    db.add_visit("u" * 32, (TODAY - timedelta(days=5)).isoformat(), "Sukkur", "PK", "ro")
    d = dashboard.data(db, TODAY)
    assert d["visits"] == [[0, 5, 1]] and d["users"][0]["days"] == 2


def test_csv_hides_private_savings(engine):
    c = _active(engine, "923005555555", "Dadu")
    uid = engine.uid("923005555555")
    engine.db.set_plan(uid, "buffer", 6000)
    engine.db.ledger_add(uid, "save", 500)
    assert ",Buffer,500" in dashboard.users_csv(engine.db, TODAY)
    engine.db.x("UPDATE users SET private=1 WHERE uid=?", (uid,))
    out = dashboard.users_csv(engine.db, TODAY)
    assert out.splitlines()[0].startswith("code,district") and ",Buffer,hidden" in out


# the page and its password
@pytest.fixture
def admin(tmp_path):
    s = Settings.from_env({"WHATSAPP_TOKEN": "t", "WHATSAPP_PHONE_NUMBER_ID": "1", "WHATSAPP_APP_SECRET": "x",
                           "WHATSAPP_VERIFY_TOKEN": "v", "REHNUMA_SALT": "x" * 48, "REHNUMA_DB": str(tmp_path / "r.db"),
                           "REHNUMA_DB_KEY": "k" * 40, "REHNUMA_ADMIN_TOKEN": TOKEN})
    return TestClient(create_app(s, sender=FakeSender(), background_worker=False))


def auth(pw=TOKEN):
    return {"Authorization": "Basic " + base64.b64encode(f"admin:{pw}".encode()).decode()}


def test_admin_needs_password(admin):
    for url in ("/admin", "/admin/api/data", "/admin/api/users.csv", "/admin/map.json"):
        r = admin.get(url)
        assert r.status_code == 401 and "Basic" in r.headers["www-authenticate"]
        assert admin.get(url, headers=auth("wrong-password")).status_code == 401
        assert admin.get(url, headers=auth()).status_code == 200


def test_admin_page_and_data(admin):
    r = admin.get("/admin", headers=auth())
    assert "Every woman, by code" in r.text and "/admin/api/data" in r.text
    assert r.headers["cache-control"] == "no-store" and "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert "fonts.googleapis" not in r.text          # loads nothing from outside the server
    d = admin.get("/admin/api/data", headers=auth()).json()
    assert d["users"] == [] and d["visits"] == [] and "generated" in d
    m = admin.get("/admin/map.json", headers=auth()).json()
    assert {p["name"] for p in m["provinces"]} >= {"Sindh", "Punjab", "Balochistan", "Khyber Pakhtunkhwa"}


def test_admin_locks_after_ten_wrong_passwords(admin):
    for _ in range(10):
        assert admin.get("/admin", headers=auth("nope")).status_code == 401
    assert admin.get("/admin", headers=auth()).status_code == 429


def test_admin_off_without_token(tmp_path):
    s = Settings.from_env({"REHNUMA_DEV": "1", "REHNUMA_DB": str(tmp_path / "r.db")})
    c = TestClient(create_app(s, sender=FakeSender(), background_worker=False))
    assert c.get("/admin", headers=auth()).status_code == 404


def test_short_admin_token_blocks_start():
    s = Settings.from_env({"REHNUMA_ADMIN_TOKEN": "short", "REHNUMA_SALT": "x" * 48})
    assert any("REHNUMA_ADMIN_TOKEN" in p for p in s.problems())
    assert not any("REHNUMA_ADMIN_TOKEN" in p for p in Settings.from_env({"REHNUMA_ADMIN_TOKEN": TOKEN}).problems())


def test_built_page_is_current():
    from tools.build_dashboard import build
    assert (PKG_DIR / "admin" / "index.html").read_text(encoding="utf-8") == build(demo=False)
    assert "Demo with made-up sample data" in build(demo=True)
