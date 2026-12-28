"""2.6.1: fixes from a full walk of every menu option (sandbox testing)."""
import pytest

from rehnuma.replies import Options, Text
from rehnuma.texts import T
from rehnuma.whatsapp import failed_sends, parse_webhook, to_payload
from tests.conftest import Chat
from tests.test_app import setup  # noqa: F401  (fixture)

NOT_FOUND = T["not_found"][0][:20]


def test_period_menu_says_next_period_not_next_lesson(chat):
    chat.join()
    chat.tap("m:cycle")
    titles = dict(chat.options())
    assert titles["cyc:next"] == "Agla period kab?"


def test_texts_have_no_duplicate_keys():
    import ast
    from pathlib import Path
    import rehnuma.texts as texts
    tree = ast.parse(Path(texts.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            keys = [k.value for k in node.keys if isinstance(k, ast.Constant)]
            assert len(keys) == len(set(keys)), [k for k in keys if keys.count(k) > 1]


@pytest.mark.parametrize("word,key", [("shukriya", "st_thanks"), ("Thanks!", "st_thanks"), ("شکریہ", "st_thanks"),
                                      ("ok", "st_ok"), ("theek hai", "st_ok"), ("acha", "st_ok"), ("👍", "st_ok"),
                                      ("🌸🌸", "st_ok"), ("khuda hafiz", "st_bye"), ("bye", "st_bye")])
def test_everyday_words_get_a_kind_reply_not_no_answer(chat, engine, word, key):
    chat.join()
    out = chat.say(word)
    assert NOT_FOUND not in out and any(T[key][i][:12] in out for i in range(4))
    assert not engine.db.q("SELECT * FROM unanswered")


def test_ok_still_picks_yes_when_there_is_a_yes_button(chat):
    chat.join()
    chat.tap("m:bachat")
    chat.say("ok")  # age question: Haan / Nahi
    assert any(o[0] == "link:go" for o in chat.options())


def test_lone_question_mark_shows_menu(chat):
    chat.join()
    chat.say("?")
    assert any(o[0] == "door:periods" for o in chat.options())


@pytest.mark.parametrize("text", ["period kab aata hai", "mujhe dard hai", "shukriya", "haan"])
def test_question_while_asked_for_city_is_not_saved_as_city(engine, text):
    c = Chat(engine)
    c.say("salam")
    c.say("1")
    c.say(text)
    u = engine.db.get_user(engine.uid(c.phone))
    assert u["district"] is None and u["state"] == "district"
    c.say("Thatta")
    assert engine.db.get_user(engine.uid(c.phone))["district"] == "Thatta"


@pytest.mark.parametrize("text,district", [("Gulshan e Iqbal Karachi", "Karachi"), ("Hyderabad Latifabad", "Hyderabad"),
                                           ("Mithi", "Mithi"), ("کراچی", "Karachi")])
def test_city_with_area_name(engine, text, district):
    c = Chat(engine)
    c.say("salam")
    c.say("1")
    c.say(text)
    assert engine.db.get_user(engine.uid(c.phone))["district"] == district


def test_old_born_button_does_nothing_without_a_birth_plan(chat, engine):
    chat.join()
    chat.tap("m:bachat"); chat.tap("age:yes"); chat.tap("link:go")
    chat.tap("goal:pick"); chat.tap("goal:school"); chat.tap("gw:school:100")
    chat.tap("b:born")
    assert engine.db.get_user(engine.uid(chat.phone))["born"] is None
    chat.tap("b:bag")
    assert engine.db.get_user(engine.uid(chat.phone))["state"] == ""


# WhatsApp
def _msg(**m):
    return {"entry": [{"changes": [{"value": {"messages": [{"from": "923001234567", "id": "x", **m}]}}]}]}


def test_reactions_are_ignored_and_welcome_request_starts_chat():
    assert parse_webhook(_msg(type="reaction", reaction={"emoji": "👍", "message_id": "a"})) == []
    got = parse_webhook(_msg(type="request_welcome"))
    assert got[0].kind == "text" and got[0].text == "salam"


def test_long_list_rows_keep_full_words_in_description():
    long = "Bachon mein waqfa (family planning)"
    opts = [(f"kb:{i}", f"Q{i}") for i in range(4)] + [("kb:a_fp", long)]
    row = to_payload("1", Options("pick", opts))["interactive"]["action"]["sections"][0]["rows"][-1]
    assert len(row["title"]) <= 24 and row["title"].endswith("…") and row["description"] == long
    short = to_payload("1", Options("pick", opts[:4]))["interactive"]["action"]["sections"][0]["rows"][0]
    assert "description" not in short


def test_failed_delivery_statuses_are_reported_without_number():
    payload = {"entry": [{"changes": [{"value": {"statuses": [
        {"id": "s1", "status": "failed", "recipient_id": "923001234567",
         "errors": [{"code": 131053, "title": "Media upload error", "error_data": {"details": "could not download"}}]},
        {"id": "s2", "status": "read", "recipient_id": "923001234567"}]}}]}]}
    got = failed_sends(payload)
    assert got == ["131053 Media upload error: could not download"] and "923001234567" not in got[0]


def test_app_logs_failed_status(setup, caplog):
    from tests.test_app import signed
    client, sender = setup
    payload = {"entry": [{"changes": [{"value": {"statuses": [
        {"id": "s1", "status": "failed", "errors": [{"code": 131030, "title": "Recipient not in allowed list"}]}]}}]}]}
    raw, headers = signed(payload)
    r = client.post("/webhook", content=raw, headers=headers)
    assert r.status_code == 200
    assert "131030" in caplog.text and client.get("/health").json()["send_failed"] == 1
