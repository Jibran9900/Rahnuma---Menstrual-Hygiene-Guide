from rehnuma.replies import Image, Inbound


def test_salam_gets_welcome_and_consent(chat):
    out = chat.say("salam")
    assert "Rehnuma" in out and "DELETE" in out
    assert [cid for cid, _ in chat.options()] == ["c:yes", "c:no"]


def test_consent_district_then_menu(chat, engine):
    chat.say("salam")
    assert "zile" in chat.say("1")
    out = chat.say("Karachi")
    assert "Mahwari" in out and "Meri bachat" in out and "Maa ka sukoon" in out
    assert engine.db.get_user(engine.uid("923001234567"))["district"] == "Karachi"


def test_declining_consent_keeps_nothing(chat, engine):
    chat.say("salam")
    assert "save nahi" in chat.say("2")
    assert engine.db.get_user(engine.uid("923001234567")) is None


def test_phone_number_is_never_stored(chat, engine):
    chat.join()
    dump = "\n".join(engine.db.con.iterdump())
    assert "923001234567" not in dump and "3001234567" not in dump


def test_urdu_district_is_normalised(chat, engine):
    chat.join("کراچی")
    assert engine.db.get_user(engine.uid("923001234567"))["district"] == "Karachi"


def test_pain_answer_in_roman_urdu(chat):
    chat.join()
    out = chat.say("period mein dard")
    assert "garam" in out and "lady doctor" in out


def test_urdu_question_gets_urdu_answer(chat):
    chat.join()
    out = chat.say("پیریڈ میں نہانا چاہیے؟")
    assert "نہانا محفوظ" in out


def test_english_question_gets_english_answer(chat):
    chat.join()
    assert "hot water bottle" in chat.say("Is period pain normal?")


def test_emergency_with_1122_and_picture_card(chat):
    chat.join()
    out = chat.say("pregnant hoon aur khoon aa raha hai")
    assert "1122" in out and "hospital" in out
    assert any(isinstance(r, Image) and r.path == "cards/bleed.png" for r in chat.last)


def test_emergency_answered_even_before_consent(chat):
    out = chat.say("delivery ke baad bohat khoon aa raha hai")
    assert "1122" in out and "Shuru karein" in out


def test_period_then_next_predicts(chat):
    chat.join()
    chat.say("PERIOD 01-11-2026")
    chat.say("PERIOD 29-11-2026")
    out = chat.say("NEXT")
    assert "27 Dec 2026" in out and "28 din" in out


def test_next_without_dates_asks_for_period(chat):
    chat.join()
    assert "PERIOD" in chat.say("NEXT")


def test_menu_numbers_open_topics(chat):
    chat.join()
    chat.say("MENU")
    assert "Pehla period sabaq" in chat.say("1")   # the periods door
    out = chat.say("1")
    assert "Period ka dard" in out
    out = chat.say("2")
    assert "garam" in out


def test_picture_cards(chat):
    chat.join()
    chat.say("MENU")
    chat.say("4")
    assert any(isinstance(r, Image) and r.path == "cards/all.png" for r in chat.last)
    out = chat.tap("card:swell")
    assert "1122" in out


def test_language_menu_locks_language(chat):
    chat.join()
    chat.say("LANG")
    out = chat.tap("lang:sd")
    assert "سنڌي" in out
    assert "سور" in chat.say("period mein dard")


def test_delete_erases_everything(chat, engine):
    chat.join()
    chat.say("PERIOD")
    chat.say("DELETE")
    out = chat.say("1")
    assert "mita diya" in out
    uid = engine.uid("923001234567")
    assert engine.db.get_user(uid) is None and engine.db.periods(uid) == []


def test_unknown_question_is_logged_without_numbers(chat, engine):
    chat.join()
    out = chat.say("mera number 03001234567 hai cricket kab hai")
    assert "jawab abhi mere paas nahi" in out
    row = engine.db.q("SELECT text FROM unanswered")[0]
    assert "03001234567" not in row["text"]


def test_voice_note_failure_asks_to_type(engine):
    out = engine.handle("923001111111", Inbound(kind="voice_failed"))
    assert "likh kar" in out[0].body


def test_voice_note_text_is_answered(chat, engine):
    chat.join()
    out = engine.handle("923001234567", Inbound(text="mahwari mein nahana chahiye", kind="voice"))
    assert "nahana mehfooz" in out[0].body
