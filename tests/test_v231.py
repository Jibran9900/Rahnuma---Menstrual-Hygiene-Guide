"""2.3.1: every screen after the main menu has a way back."""
from rehnuma.replies import Options


def ids(chat):
    return [i for i, _ in chat.options(nav=True)]


def test_main_menu_has_no_back(chat):
    chat.join()
    assert "nav:back" not in ids(chat)
    chat.say("menu")
    assert "nav:back" not in ids(chat)


def test_submenu_has_back_that_returns_to_menu(chat):
    chat.join()
    chat.tap("door:periods")
    assert ids(chat)[-1] == "nav:back"
    chat.tap("nav:back")
    assert "door:periods" in ids(chat) and "nav:back" not in ids(chat)


def test_back_goes_one_level_at_a_time(chat):
    chat.join()
    chat.tap("door:periods")
    door = ids(chat)
    chat.tap("m:periods")
    assert ids(chat)[-1] == "nav:back"
    chat.tap("nav:back")
    assert ids(chat) == door


def test_every_list_fits_whatsapp_with_back(chat):
    chat.join()
    for topic in ("periods", "pregnancy", "after"):
        chat.tap(f"m:{topic}")
        o = ids(chat)
        assert len(o) <= 10 and o[-1] == "nav:back"


def test_long_topic_pages_with_more(chat):
    chat.join()
    chat.tap("m:periods")
    first = ids(chat)
    assert "tp:periods:1" in first
    chat.tap("tp:periods:1")
    second = ids(chat)
    assert second[-1] == "nav:back" and not set(second[:-1]) & set(first)
    chat.tap("nav:back")
    assert ids(chat) == first


def test_answer_has_back_and_menu(chat):
    chat.join()
    chat.tap("m:periods")
    topic = ids(chat)
    chat.tap("kb:p_normal")
    nav = [r for r in chat.last if isinstance(r, Options)][-1]
    assert [i for i, _ in nav.options] == ["nav:back", "m:menu"]
    chat.tap("nav:back")
    assert ids(chat) == topic


def test_typed_back_words(chat):
    chat.join()
    chat.tap("door:periods")
    door = ids(chat)
    chat.tap("m:periods")
    chat.say("wapas")
    assert ids(chat) == door
    chat.say("back")
    assert "door:periods" in ids(chat)


def test_typed_number_picks_back(chat):
    chat.join()
    chat.tap("door:periods")
    n = len(ids(chat))
    chat.say(str(n))
    assert "door:periods" in ids(chat)


def test_back_leaves_mood_check_without_keeping_answers(chat, engine):
    chat.join()
    assert engine._mood_ready()
    chat.tap("mood:go")
    assert ids(chat)[-1] == "nav:back"
    chat.tap("mq:1:2")
    chat.tap("nav:back")
    u = engine.db.get_user(engine.uid(chat.phone))
    assert "mood" not in u["data"]


def test_back_in_every_language(chat):
    from rehnuma.texts import t
    for L in ("ro", "ur", "sd", "en"):
        assert t("back", L).startswith("⬅")
