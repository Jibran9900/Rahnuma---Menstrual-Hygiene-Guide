"""v2.2.0: three-door menu, courses, mood check, helpline, more savings goals, help and shop kept apart."""
import json
import random
from datetime import timedelta

import pytest

from conftest import PHONE, TODAY, Chat
from rehnuma.config import ROOT_DIR, Settings
from rehnuma.db import DB
from rehnuma.engine import COURSES, MOOD_IDS, Engine
from rehnuma.kb import KB, is_qa
from rehnuma.replies import Options, Text
from rehnuma.texts import T
from rehnuma.wallet import DemoWallet


def make_engine(kb=None, **env):
    base = {"REHNUMA_DEV": "1"}
    base.update(env)
    s = Settings.from_env(base)
    db = DB(":memory:")
    kb = kb or KB.load(str(ROOT_DIR / "kb" / "knowledge_base.json"))
    return Engine(s, db, kb, DemoWallet(db), today=lambda: TODAY, rng=random.Random(3))


def approve(kb, ids):
    for e in kb.entries:
        if e.id in ids:
            e.review = {"status": "Approved", "comment": "", "reviewed_hash": e.content_hash()}


def ids(chat):
    return [cid for cid, _ in chat.options()]


# menu doors
def test_main_menu_has_three_doors_and_shop_after_health(chat):
    chat.join()
    chat.say("MENU")
    rows = ids(chat)
    assert rows[:3] == ["door:periods", "m:pregnancy", "door:after"]
    assert "door:money" in rows and rows.index("m:shop") > rows.index("door:money")
    assert len(rows) <= 10


def test_doors_open_their_parts(chat):
    chat.join()
    chat.tap("door:periods")
    assert ids(chat) == ["m:periods", "crs:pehla", "crs:maabeti", "m:cycle"]
    chat.tap("door:after")
    assert ids(chat) == ["m:after", "mood:start", "crs:sukoon"]
    chat.tap("door:money")
    assert ids(chat) == ["m:bachat", "crs:paisa"]


def test_doors_hide_unreviewed_courses_and_mood_check():
    kb = KB.load(str(ROOT_DIR / "kb" / "knowledge_base.json"))
    approve(kb, ["p_pain"])
    kb.approved_only = True
    chat = Chat(make_engine(kb))
    chat.join()
    chat.tap("door:periods")
    assert ids(chat) == ["m:periods", "m:cycle"]
    chat.tap("door:after")
    assert ids(chat) == ["m:after"]
    assert "jaanch" in chat.say("SUKOON")
    assert "jaanch" in chat.say("SABAQ")


# courses
def test_pehla_period_course_runs_in_order_then_restarts(chat):
    chat.join()
    out = chat.tap("crs:pehla")
    assert "Sabaq 1" in out and "(1 / 5)" in out
    for n in range(2, 5):
        assert f"Sabaq {n}" in chat.tap("crs:pehla")
    out = chat.tap("crs:pehla")
    assert "Sabaq 5" in out and "Shabash" in out
    assert "Shabash" in chat.tap("crs:pehla")
    assert "Sabaq 1" in chat.tap("crsa:pehla")


def test_typed_next_lesson_and_progress_is_kept(chat, engine):
    chat.join()
    chat.tap("crs:paisa")
    assert "Paisa Sabaq 2" in chat.say("1")      # "Agla sabaq" is option 1
    u = engine.db.get_user(engine.uid(PHONE))
    assert u["data"]["crs"]["paisa"] == 2


def test_mother_daughter_lessons_offer_sharing():
    chat = Chat(make_engine())
    chat.join()
    assert "forward" in chat.tap("crs:maabeti")
    chat2 = Chat(make_engine(REHNUMA_BOT_NUMBER="+92 300 0000000"))
    chat2.join()
    assert "https://wa.me/923000000000?text=salam" in chat2.tap("crs:maabeti")


def test_sabaq_lists_all_courses(chat):
    chat.join()
    chat.say("SABAQ")
    assert ids(chat) == [f"crs:{c}" for c in COURSES]


def test_lessons_and_mood_items_are_never_matched_as_answers(kb):
    for e in kb.entries:
        if not is_qa(e):
            for title in e.title.values():
                status, found, _ = kb.decide(title)
                assert all(is_qa(x) for x in found), title


def test_every_new_entry_waits_for_doctor_review(kb):
    new = [e for e in kb.entries if e.topic.startswith("lesson:") or e.topic == "mood" or e.id in ("a_ppd", "a_family")]
    assert len(new) == 26
    assert all(not e.approved() for e in new)
    assert all(set(e.answers) == {"ro", "ur", "sd", "en"} and all(e.answers.values()) for e in new)


# mood check
def start_mood(chat):
    chat.join()
    out = chat.say("SUKOON")
    assert "3 chhote sawal" in out and "save nahi" in out
    out = chat.tap("mood:go")
    assert "Sawal 1 of 3" in out
    assert len(chat.options()) == 4


def test_mood_check_low(chat):
    start_mood(chat)
    chat.tap("mq:1:0")
    chat.tap("mq:2:1")
    out = chat.tap("mq:3:no")
    assert "theek chal rahi" in out and "tashkhees nahi" in out


def test_mood_check_suggests_support_and_course(chat):
    start_mood(chat)
    assert "Sawal 2" in chat.tap("mq:1:2")
    assert "Sawal 3" in chat.tap("mq:2:1")
    out = chat.tap("mq:3:no")
    assert "dil bhaari" in out and "Lady Health Worker" in out
    assert "crs:sukoon" in ids(chat)


def test_mood_check_typed_answers(chat):
    start_mood(chat)
    assert "Sawal 2" in chat.say("4")       # nearly every day
    assert "Sawal 3" in chat.say("3")       # more than half the days
    out = chat.say("nahi")
    assert "dil bhaari" in out


def test_harm_answer_goes_to_self_harm_message_with_helpline():
    chat = Chat(make_engine(REHNUMA_HELPLINE="Test helpline 0000"))
    start_mood(chat)
    chat.tap("mq:1:0")
    chat.tap("mq:2:0")
    out = chat.tap("mq:3:yes")
    assert "1122" in out and "Test helpline 0000" in out


def test_mood_score_is_not_kept(chat, engine):
    start_mood(chat)
    chat.tap("mq:1:3")
    chat.tap("mq:2:3")
    chat.tap("mq:3:no")
    u = engine.db.get_user(engine.uid(PHONE))
    assert "mood" not in u["data"] and u["data"]["mood_last"] == TODAY.isoformat()
    rows = engine.db.q("SELECT uid, topic FROM events WHERE kind='mood'")
    assert [(r["uid"], r["topic"]) for r in rows] == [("", "support")]


def test_self_harm_message_shows_helpline_only_when_set(chat):
    chat.join()
    assert "Rozan 0304-111-1741" in chat.say("main marna chahti hoon")  # 2.4.0: a checked helpline by default
    chat0 = Chat(make_engine(REHNUMA_HELPLINE=""))
    chat0.join()
    assert "📞" not in chat0.say("main marna chahti hoon")
    chat2 = Chat(make_engine(REHNUMA_HELPLINE="Test helpline 0000"))
    chat2.join()
    assert "Test helpline 0000" in chat2.say("main marna chahti hoon")


def test_mood_answers_offer_the_check(chat):
    chat.join()
    out = chat.say("delivery ke baad depression")
    assert "postpartum depression" in out.lower()
    assert "mood:start" in ids(chat) and "crs:sukoon" in ids(chat)


def test_family_answer(chat):
    chat.join()
    assert "Bina ilzaam" in chat.say("ghar wale naye maa ki madad kaise karein")


def test_menu_nudges_after_birth_once_a_week(chat, engine):
    chat.join()
    u = engine.db.get_user(engine.uid(PHONE))
    u["born"] = (TODAY - timedelta(days=20)).isoformat()
    engine.db.save_user(u)
    assert "SUKOON likh kar" in chat.say("MENU")
    assert "SUKOON likh kar" not in chat.say("MENU")


def test_no_nudge_in_the_first_days_or_without_a_birth(chat, engine):
    chat.join()
    assert "SUKOON likh kar" not in chat.say("MENU")
    u = engine.db.get_user(engine.uid(PHONE))
    u["born"] = (TODAY - timedelta(days=3)).isoformat()
    engine.db.save_user(u)
    assert "SUKOON likh kar" not in chat.say("MENU")


def test_mood_ids_exist(kb):
    assert all(i in kb.by_id for i in MOOD_IDS)


# savings goals
def link(chat):
    chat.join()
    chat.say("BACHAT")
    chat.say("haan")
    return chat.say("1")


def test_due_date_prompt_offers_another_goal(chat):
    out = link(chat)
    assert "goal:pick" in ids(chat) and "Doosra maqsad" in out


def test_school_fees_goal(chat, engine):
    link(chat)
    chat.tap("goal:pick")
    assert ids(chat) == ["goal:birth", "goal:school", "goal:pads", "goal:buffer"]
    chat.tap("goal:school")
    out = chat.tap("gw:school:200")
    assert "Bachon ki taleem" in out and "PKR 5,200" in out
    assert engine.db.get_plan(engine.uid(PHONE))["kind"] == "school"
    out = chat.tap("plan:now")
    assert "PKR 200" in out
    chat.say("BACHAT")
    assert "b:goal" in ids(chat) and "b:save" in ids(chat)


def test_typed_months_still_work_with_goal_button(chat):
    link(chat)
    out = chat.say("6")
    assert "PKR" in out and "g:" in " ".join(ids(chat))


def test_goal_needs_adult_and_wallet(chat):
    chat.join()
    out = chat.tap("gw:school:100")
    assert "18" in out
    assert chat.e.db.get_plan(chat.e.uid(PHONE)) is None


def test_bad_goal_ids_are_ignored(chat, engine):
    link(chat)
    chat.tap("gw:school:9999")
    chat.tap("gw:rocket:100")
    assert engine.db.get_plan(engine.uid(PHONE)) is None


# help and shop kept apart
def test_health_content_never_sells(kb):
    for e in kb.entries:
        if e.id == "p_where_pads":
            continue      # she asked where to get pads
        for text in e.answers.values():
            assert "kamfit" not in text.lower() and "neatex" not in text.lower(), e.id


def test_new_texts_fit_whatsapp_rows():
    for key in ("m_after2", "m_money", "d_questions", "d_pehla", "d_maabeti", "d_mood", "d_sukoon", "d_paisa", "c_next",
                "c_again", "mood_go", "mood_later", "ms_0", "ms_1", "ms_2", "ms_3", "goal_other", "bm_goal", "g_birth",
                "g_school", "g_pads", "g_buffer"):
        assert all(len(x) <= 24 for x in T[key]), key
    for key in ("c_next", "c_again", "c_menu", "mood_go", "mood_later", "goal_other"):
        assert all(len(x) <= 20 for x in T[key]), key      # these can be reply buttons


def test_helpline_setting_is_trimmed():
    s = Settings.from_env({"REHNUMA_DEV": "1", "REHNUMA_HELPLINE": "  x" * 60, "REHNUMA_BOT_NUMBER": "+92-300 123"})
    assert len(s.helpline) <= 80 and s.bot_number == "92300123"


def test_pilot_summary_counts_lessons_mood_and_goals(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT_DIR))
    from tools.needs_map import build
    dbp = tmp_path / "r.db"
    db = DB(str(dbp))
    eng = Engine(Settings.from_env({"REHNUMA_DEV": "1"}), db, KB.load(str(ROOT_DIR / "kb" / "knowledge_base.json")),
                 DemoWallet(db), today=lambda: TODAY, rng=random.Random(3))
    chat = Chat(eng)
    start_mood(chat)
    chat.tap("mq:1:3"); chat.tap("mq:2:3"); chat.tap("mq:3:no")
    chat.tap("crs:pehla"); chat.tap("crs:pehla")
    build(str(dbp), str(tmp_path / "out"))
    text = (tmp_path / "out" / "pilot_summary.md").read_text(encoding="utf-8")
    assert "Lessons read: 2, by course: pehla 2" in text
    assert "Mood checks: 1 (doing OK 0, support suggested 1, urgent 0)" in text
