from datetime import date, timedelta

import pytest

from rehnuma import safety
from rehnuma.bot import Rehnuma
from rehnuma.kb import KnowledgeBase
from rehnuma.language import detect_language
from rehnuma.store import Store, hash_user

PHONE = "923001234567"


@pytest.fixture
def kb():
    return KnowledgeBase()


@pytest.fixture
def bot(kb):
    today = {"d": date(2026, 10, 22)}
    b = Rehnuma(kb, Store(":memory:"), today=lambda: today["d"])
    b._today_box = today
    return b


def onboard(bot, district="Karachi"):
    bot.handle(PHONE, "salam")
    bot.handle(PHONE, "1")
    return bot.handle(PHONE, district)


# language
@pytest.mark.parametrize("text,lang", [
    ("ماہواری میں درد", "ur"),
    ("period mein dard kyun hota hai", "ru"),
    ("Why do I get cramps?", "en"),
])
def test_language(text, lang):
    assert detect_language(text) == lang


# retrieval: each phrasing must reach the right vetted answer
@pytest.mark.parametrize("question,entry", [
    ("period mein bohat dard hota hai kya karun", "PN01"),
    ("پیٹ میں درد ہے", "PN01"),
    ("mujhe period mein nahana chahiye ya nahi", "MY01"),
    ("ماہواری میں نہانا ٹھیک ہے؟", "MY01"),
    ("How often should I change pad", "HY01"),
    ("likoria se kamzori", "MY05"),
    ("safed pani aata hai", "PB05"),
    ("achar kha sakti hun period mein", "MY02"),
    ("delivery ke bad khun kitne din", "PP01"),
    ("bacha hone ke baad periods kab", "PP05"),
    ("chille mein nahana", "PP03"),
    ("beti ko period ke bare mein kaise batau", "PU02"),
    ("کپڑا کیسے دھوئیں", "HY02"),
    ("period late hai", "PB04"),
    ("kya ye private hai", "AB01"),
])
def test_retrieval(kb, question, entry):
    top = kb.search(question)[0]
    assert top.entry_id == entry and top.score >= 0.42


@pytest.mark.parametrize("question", ["what is the capital of france", "cricket score", "tell me a joke"])
def test_off_topic_not_answered(kb, question):
    assert kb.search(question)[0].score < 0.42


# safety
@pytest.mark.parametrize("text,kind", [
    ("main pregnant hoon aur khoon aa raha hai", "emergency"),
    ("حمل میں خون آ رہا ہے", "emergency"),
    ("har ghante pad bhar jata hai khoon ruk nahi raha", "emergency"),
    ("delivery ke baad bukhar aur badbu", "emergency"),
    ("I fainted during my period", "emergency"),
    ("pait mein shadeed dard hai", "urgent"),
    ("main khudkushi karna chahti hoon", "crisis"),
    ("مرنا چاہتی ہوں", "crisis"),
    ("I want to hurt my baby", "crisis"),
])
def test_red_flags(text, kind):
    flag = safety.check(text)
    assert flag and flag.kind == kind


@pytest.mark.parametrize("text", ["period mein dard", "safed pani", "how often change pad", "chille mein nahana"])
def test_no_false_alarm(text):
    assert safety.check(text) is None


def test_red_flag_beats_onboarding(bot):
    reply = bot.handle(PHONE, "pregnant hoon aur bleeding ho rahi hai")
    assert "1122" in reply


def test_crisis_gives_helpline(bot):
    onboard(bot)
    assert "7786264" in bot.handle(PHONE, "I want to end my life")


# conversation flow
def test_onboarding_and_answer(bot):
    menu = onboard(bot)
    assert "1." in menu and "PERIOD" in menu
    assert "garam pani" in bot.handle(PHONE, "period ka dard kaise kam karein")


def test_district_word_does_not_switch_language(bot):
    menu = onboard(bot, "Karachi")
    assert "topic ka number" in menu  # stays in Roman Urdu


def test_no_answer_before_consent(bot):
    bot.handle(PHONE, "salam")
    assert "1" in bot.handle(PHONE, "period pain")  # repeats welcome


def test_topic_menu_selection(bot):
    onboard(bot)
    topic = bot.handle(PHONE, "4")
    assert "1." in topic
    assert "nahana" in bot.handle(PHONE, "1").lower()


def test_unmatched_logged_without_identity(bot):
    onboard(bot)
    bot.handle(PHONE, "my number is 03001234567 and who won cricket")
    row = bot.store.db.execute("SELECT * FROM unmatched").fetchone()
    assert "0300" not in row["text"] and row["district"] == "Karachi"
    assert "user_hash" not in row.keys()


def test_phone_never_stored(bot):
    onboard(bot)
    bot.handle(PHONE, "period ka dard")
    dump = "\n".join(bot.store.db.iterdump())
    assert PHONE not in dump and hash_user(PHONE) in dump


def test_cycle_prediction(bot):
    onboard(bot)
    box = bot._today_box
    for start in [date(2026, 7, 1), date(2026, 7, 29), date(2026, 8, 26)]:
        box["d"] = start
        bot.handle(PHONE, "PERIOD")
    box["d"] = date(2026, 9, 1)
    reply = bot.handle(PHONE, "NEXT")
    assert "23 September" in reply  # 26 Aug + 28 days


def test_irregular_cycle_flagged(bot):
    onboard(bot)
    box = bot._today_box
    for start in [date(2026, 6, 1), date(2026, 7, 20)]:  # 49 day gap
        box["d"] = start
        reply = bot.handle(PHONE, "PERIOD")
    assert "35" in reply


def test_delete_erases_everything(bot):
    onboard(bot)
    bot.handle(PHONE, "PERIOD")
    bot.handle(PHONE, "period ka dard")
    bot.handle(PHONE, "DELETE")
    h = hash_user(PHONE)
    for table in ("users", "cycles", "events"):
        assert bot.store.db.execute(f"SELECT COUNT(*) FROM {table} WHERE user_hash=?", (h,)).fetchone()[0] == 0


def test_every_entry_has_all_languages(kb):
    for e in kb.entries.values():
        for lang in ("en", "ru", "ur"):
            assert e["answer"][lang].strip() and e["questions"][lang]
