"""Version 2.0.1: messages the danger check used to miss, the safety net, code guessing limits,
order codes that never run out, and doctor approved answers by default."""
import random

import pytest

from rehnuma.config import Settings
from rehnuma.danger import detect, worrying
from rehnuma.db import DB

from conftest import Chat


@pytest.mark.parametrize("text,key", [
    ("sar mein bohat dard hai aur nazar dhundli hai", "head"),
    ("sar mein bohat tez dard hai, pregnant hoon", "head"),
    ("sir mein bahut zyada dard aur ankhon ke aage andhera", "head"),
    ("severe headache and blurry vision", "head"),
    ("baby not moving since morning", "baby"),
    ("my baby is not kicking today", "baby"),
    ("bachay ki harkat kam hai", "baby"),
    ("my water broke", "water"),
    ("I think my waters have broken", "water"),
    ("pani ki thaili phat gayi", "water"),
    ("pet mein shadeed dard hai", "pain"),
    ("achanak pet mein bohat tez dard", "pain"),
    ("I want to die", "selfharm"),
    ("I don't want to live anymore", "selfharm"),
    ("i feel like ending it all", "selfharm"),
    ("mera zinda nahi rehna", "selfharm"),
    ("khudkushi ka khayal aata hai", "selfharm"),
    ("main marna chahti hoon", "selfharm"),
])
def test_missed_danger_signs_are_now_found(text, key):
    s = detect(text)
    assert s is not None and s.key == key, (text, s)


@pytest.mark.parametrize("text", [
    "sar mein dard hai",
    "period mein pet mein shadeed dard hota hai",
    "din mein kitna pani peena chahiye",
    "baby ko kitni baar feed karoon",
    "bacha bohat move karta hai",
])
def test_everyday_questions_stay_calm(text):
    assert detect(text) is None


def test_safety_net_on_unanswered_worrying_message(chat, engine, monkeypatch):
    chat.join()
    monkeypatch.setattr(engine.kb, "match", lambda text: (None, 0.0))  # no answer in the knowledge base
    out = chat.say("ungli mein dard hai")
    assert "⚠️" in out and "1122" in out


def test_no_safety_net_on_harmless_unanswered(chat, engine, monkeypatch):
    chat.join()
    monkeypatch.setattr(engine.kb, "match", lambda text: (None, 0.0))
    out = chat.say("kya aap ko gaana pasand hai")
    assert "1122" not in out


def test_worrying():
    assert worrying("thora khoon aaya")
    assert not worrying("khoon ki kami ke liye kya khaoon")
    assert not worrying("pad kitni dair baad badloon")


def test_agent_code_guessing_is_limited(chat):
    chat.join()
    for code in range(1000, 1005):
        assert "nahi mila" in chat.say(f"AGENT {code}")
    assert "24 ghante" in chat.say("AGENT 4821")  # even the right code is refused for now


def test_topup_guessing_is_limited(engine):
    family = Chat(engine, phone="923009999999")
    for n in range(5):
        assert "nahi mila" in family.say(f"TOPUP RB10000{n} 500")
    assert "24 ghante" in family.say("TOPUP RB100009 500")
    assert engine.db.get_user(engine.uid("923009999999")) is None


def test_new_codes_are_six_digits(chat):
    chat.join()
    chat.say("pads")
    chat.tap("s:kamfit")
    chat.tap("q:2")
    out = chat.tap("pay:cash")
    code = [w.strip("*") for w in out.split() if w.strip("*").startswith("R") and w.strip("*")[1:].isdigit()][0]
    assert len(code) == 7


def test_order_codes_never_run_out():
    db = DB(":memory:")
    rng = random.Random(1)
    for c in range(1000, 10000):
        db.x("INSERT INTO orders(code,uid,status) VALUES(?,?,?)", (f"R{c}", "z", "delivered"))
    code = db.new_order(lambda: f"R{rng.randint(1000, 9999)}", "u", "Karachi", "kamfit", 1, 100, "cash")
    assert code.startswith("R") and len(code) > 5
    assert db.q("SELECT status FROM orders WHERE code=?", (code,))[0]["status"] == "open"


BASE = {"WHATSAPP_TOKEN": "t", "WHATSAPP_PHONE_NUMBER_ID": "1", "WHATSAPP_APP_SECRET": "s",
        "WHATSAPP_VERIFY_TOKEN": "v", "REHNUMA_SALT": "x" * 48, "REHNUMA_DB_KEY": "k" * 40}


def test_production_defaults_to_doctor_approved_only():
    s = Settings.from_env(dict(BASE))
    assert s.approved_only and s.problems() == []


def test_unreviewed_answers_need_an_explicit_second_switch():
    s = Settings.from_env({**BASE, "REHNUMA_APPROVED_ONLY": "0"})
    assert any("REHNUMA_ALLOW_UNREVIEWED" in p for p in s.problems())
    s = Settings.from_env({**BASE, "REHNUMA_APPROVED_ONLY": "0", "REHNUMA_ALLOW_UNREVIEWED": "1"})
    assert not s.approved_only and s.problems() == []


def test_dev_mode_keeps_unreviewed_answers_for_testing():
    assert not Settings.from_env({"REHNUMA_DEV": "1"}).approved_only


def test_short_agent_codes_refused_in_production():
    s = Settings.from_env({**BASE, "REHNUMA_AGENT_CODES": "4821:Hyderabad,KHI-7Q4M9X2P:Karachi"})
    assert any("4821" in p and "KHI" not in p for p in s.problems())
