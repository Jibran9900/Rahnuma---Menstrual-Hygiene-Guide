import pytest

from conftest import PHONE, Chat
from rehnuma.agent import parse_sales


def test_order_with_cash(chat, engine):
    chat.join("Karachi")
    out = chat.say("pads")
    assert "Kamfit" in out and "Neatex" in out and "Demo prices" in out
    chat.tap("s:neatex")
    assert any(getattr(r, "path", "") == "products/neatex.jpg" for r in chat.last)
    chat.say("2")
    out = chat.tap("pay:cash")
    assert "Order code" in out and "PKR 800" in out
    assert engine.db.open_orders("Karachi")[0]["qty"] == 2


def test_wallet_payment_only_when_she_has_savings(chat):
    chat.join()
    chat.say("pads"); chat.tap("s:kamfit")
    chat.say("1")
    assert "Bachat wallet" not in chat.last[-1].body + "".join(t for _, t in chat.last[-1].options)


@pytest.mark.parametrize("note,items,pay", [
    ("Aaj Kamfit ke 12 packet aur Neatex ke 5 packet bechey, sab cash mein", [("Kamfit", 12), ("Neatex", 5)], "cash"),
    ("5 neatex aur 12 kamfit becha jazzcash pe", [("Neatex", 5), ("Kamfit", 12)], "wallet"),
    ("kamfit barah packet udhaar", [("Kamfit", 12)], "credit"),
    ("آج کیمفٹ کے بارہ پیکٹ اور نیٹیکس کے پانچ پیکٹ بیچے، نقد", [("Kamfit", 12), ("Neatex", 5)], "cash"),
    ("اڄ ڪيمفٽ جا 12 پيڪٽ وڪيا", [("Kamfit", 12)], "unknown"),
    ("Sold 3 packs of Kamfit today", [("Kamfit", 3)], "unknown"),
    ("aaj kuch nahi becha", [], "unknown"),
])
def test_sales_parser(note, items, pay):
    assert parse_sales(note) == (items, pay)


def test_agent_code_required(chat):
    chat.join()
    assert "nahi mila" in chat.say("AGENT 9999")


def test_agent_logs_sales_and_sees_week(chat, engine):
    chat.join()
    chat.say("AGENT 4821")
    out = chat.say("Aaj Kamfit ke 12 packet aur Neatex ke 5 packet bechey, sab cash mein")
    assert "Theek hai" in out and "PKR 3,200" in out
    out = chat.say("1")
    assert "Kamfit: 12 packet" in out and "Neatex: 5 packet" in out


def test_agent_can_reject_a_wrong_reading(chat, engine):
    chat.join()
    chat.say("AGENT 4821")
    chat.say("kamfit 4 packet")
    assert "dobara" in chat.say("2")
    assert engine.db.q("SELECT COUNT(*) AS n FROM sales")[0]["n"] == 0


def test_agent_sees_and_closes_district_orders(engine):
    woman = Chat(engine, "923001111111")
    woman.join("Karachi")
    woman.say("pads"); woman.tap("s:kamfit"); woman.say("3"); out = woman.tap("pay:cash")
    code = [w.strip("*") for w in out.split() if w.strip("*").startswith("R") and w.strip("*")[1:].isdigit()][0]
    agent = Chat(engine, "923002222222")
    agent.join("Karachi")
    agent.say("AGENT 4821")
    assert code in agent.say("ORDERS")
    assert "deliver" in agent.say(f"DONE {code}")
    assert engine.db.open_orders("Karachi") == []
    other = Chat(engine, "923003333333")
    other.join("Hyderabad")
    other.say("AGENT 5532")
    assert "koi open order nahi" in other.say("ORDERS")


def test_agent_voice_note_is_echoed(chat, engine):
    from rehnuma.replies import Inbound
    chat.join()
    chat.say("AGENT 4821")
    out = engine.handle(PHONE, Inbound(text="kamfit ke 6 packet cash", kind="voice"))
    assert "Aap ne kaha" in out[0].body


def test_agent_mode_off(chat):
    chat.join()
    chat.say("AGENT 4821")
    out = chat.tap("a:off")
    assert "band" in out
    assert "garam" in chat.say("period mein dard")
