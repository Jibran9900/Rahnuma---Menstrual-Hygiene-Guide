"""v2.3.0: the gynaecologist's vetting recorded, tighter matching, and AI replies limited to vetted answers."""
import json
import random
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from conftest import TODAY, Chat
from rehnuma.ai import AI, build_prompt
from rehnuma.config import ROOT_DIR, Settings
from rehnuma.db import DB
from rehnuma.engine import Engine
from rehnuma.kb import KB, is_qa
from rehnuma.replies import AIAnswer, Image, Options, Text
from rehnuma.texts import T
from rehnuma.wallet import DemoWallet
from tools.record_vetting import record

KB_PATH = ROOT_DIR / "kb" / "knowledge_base.json"
VETTED = [ln.strip() for ln in (ROOT_DIR / "kb" / "vetted_2026-12-06.txt").read_text().splitlines() if ln.strip()]
NEW_IN_220 = ["l_pehla_1", "l_maabeti_1", "l_sukoon_1", "l_paisa_1", "mood_q1", "mood_low", "a_ppd", "a_family"]


# ---------- vetting ----------
def test_original_41_answers_are_recorded_as_vetted():
    kb = KB.load(str(KB_PATH))
    assert len(VETTED) == 41
    assert all(kb.by_id[i].approved() for i in VETTED)
    c = kb.counts()
    assert c["urgent_approved"] == 16  # the 7 danger messages added in 2.4.0 wait for review


def test_entries_written_in_220_still_need_review():
    kb = KB.load(str(KB_PATH))
    assert not any(kb.by_id[i].approved() for i in NEW_IN_220)


def test_record_vetting_binds_to_current_wording(kb_copy):
    r = record(str(kb_copy), ["p_pain", "nope"], "Dr Test", "2026-12-06")
    assert r["approved"] == ["p_pain"] and r["unknown"] == ["nope"]
    kb = KB.load(str(kb_copy))
    assert kb.by_id["p_pain"].approved() and "Dr Test" in kb.by_id["p_pain"].review["comment"]
    raw = json.loads(kb_copy.read_text(encoding="utf-8"))
    for item in raw["entries"]:
        if item["id"] == "p_pain":
            item["answers"]["en"] += " Edited."
    kb_copy.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    assert not KB.load(str(kb_copy)).by_id["p_pain"].approved()


def test_approved_only_starts_with_the_recorded_vetting():
    kb = KB.load(str(KB_PATH), approved_only=True)
    assert kb.match("period mein dard")[0].id == "p_pain"


# ---------- matching ----------
@pytest.mark.parametrize("q", ["mujhe neend nahi aati", "neend nahi aati", "I can't sleep"])
def test_one_shared_word_is_not_enough_to_answer(q):
    kb = KB.load(str(KB_PATH))
    status, _, _ = kb.decide(q)
    assert status != "sure"


@pytest.mark.parametrize("q,eid", [("period mein dard", "p_pain"), ("pet mein dard", "p_pain"),
                                   ("pregnancy mein neend nahi aati", "g_comfort"), ("hamal mein kya khaoon", "g_food"),
                                   ("periods mein nahana", "p_bathing"), ("doodh kam aa raha hai", "a_breastfeed")])
def test_clear_questions_still_get_their_answer(q, eid):
    kb = KB.load(str(KB_PATH))
    status, entries, _ = kb.decide(q)
    assert status == "sure" and entries[0].id == eid


def test_every_entrys_own_first_question_still_matches_it():
    kb = KB.load(str(KB_PATH))
    misses = []
    for e in kb.entries:
        if not is_qa(e) or e.urgent:
            continue
        for lang in ("ro", "en"):
            qs = e.questions.get(lang) or []
            if qs:
                status, got, _ = kb.decide(qs[0])
                if status == "none" or e not in got:
                    misses.append((e.id, qs[0]))
    assert not misses, misses


# ---------- AI ----------
class FakeAI:
    enabled = True

    def __init__(self, reply="Pakistan ka darul hukumat Islamabad hai. Sehat ke sawal ke liye menu dekhein.", fail=False,
                 engine_ref=None):
        self.reply, self.fail, self.prompts, self.engine_ref, self.lock_free = reply, fail, [], engine_ref, None

    def answer(self, prompt, system=""):
        self.prompts.append(prompt)
        self.systems = getattr(self, "systems", []) + [system]
        if self.engine_ref is not None:
            lock, res = self.engine_ref[0].lock, []

            def probe():  # another thread must be able to take the engine lock while the AI is answering
                got = lock.acquire(timeout=1)
                res.append(got)
                if got:
                    lock.release()
            th = threading.Thread(target=probe)
            th.start()
            th.join()
            self.lock_free = bool(res and res[0])
        return None if self.fail else self.reply


def make(ai=None, approved_only=False):
    s = Settings.from_env({"REHNUMA_DEV": "1", "REHNUMA_APPROVED_ONLY": "1" if approved_only else "0"})
    db = DB(":memory:")
    kb = KB.load(str(KB_PATH), approved_only=approved_only)
    eng = Engine(s, db, kb, DemoWallet(db), today=lambda: TODAY, rng=random.Random(5), ai=ai)
    c = Chat(eng)
    c.join()
    return eng, c


def texts(replies):
    return [r.body for r in replies if isinstance(r, (Text, Options))]


def test_without_ai_nothing_changes():
    _, c = make()
    out = c.say("Pakistan ka capital kya hai")
    assert T["not_found"][0][:20] in out


def test_unanswered_gets_ai_reply_label_and_menu():
    ai = FakeAI(reply="Sir dard mein aaram aur paani madad karte hain. Sehat ke liye menu dekhein: Islamabad")
    _, c = make(ai)
    c.say("Pakistan ka capital kya hai")
    bodies = texts(c.last)
    assert "Islamabad" in bodies[0] and T["ai_label"][0] in bodies[0]
    assert isinstance(c.last[-1], Options) and any(o[0] == "door:periods" for o in c.last[-1].options)
    assert not any(T["not_found"][0][:20] in b for b in bodies)


def test_ask_gets_ai_reply_before_the_did_you_mean_options():
    ai = FakeAI(reply="Neend ki kami thakan laati hai.")
    _, c = make(ai)
    c.say("mujhe neend nahi aati")
    assert "Neend ki kami" in texts(c.last)[0]
    assert isinstance(c.last[-1], Options) and any(o[0].startswith("kb:") for o in c.last[-1].options)


def test_ai_failure_falls_back_to_the_fixed_reply():
    _, c = make(FakeAI(fail=True))
    c.say("Pakistan ka capital kya hai")
    bodies = texts(c.last)
    assert T["not_found"][0][:20] in bodies[0] and isinstance(c.last[-1], Options)


def test_danger_signs_never_go_to_ai():
    ai = FakeAI()
    _, c = make(ai)
    c.say("baby not moving")
    assert ai.prompts == [] and any(isinstance(r, Image) for r in c.last)


def test_worrying_message_keeps_the_safety_net(monkeypatch):
    import rehnuma.engine as engine_mod
    monkeypatch.setattr(engine_mod.danger, "worrying", lambda text: True)
    ai = FakeAI()
    _, c = make(ai)
    c.say("Pakistan ka capital kya hai")
    bodies = texts(c.last)
    assert "Islamabad" in bodies[0] and any(b == T["safety_net"][0] for b in bodies)


def test_prompt_carries_vetted_answers_only_in_approved_mode():
    ai = FakeAI()
    _, c = make(ai, approved_only=True)
    c.say("mujhe neend nahi aati")
    p = ai.systems[-1]
    assert "VETTED ANSWERS" in p and "mujhe neend nahi aati" in ai.prompts[-1]
    assert "mujhe neend nahi aati" not in p  # her words never sit among the rules
    kb = KB.load(str(KB_PATH))
    for e in kb.entries:
        if is_qa(e) and not e.approved():
            assert e.answer("ro")[:60] not in p


def test_ai_call_happens_outside_the_engine_lock():
    ref = []
    ai = FakeAI(engine_ref=ref)
    eng, c = make(ai)
    ref.append(eng)
    c.say("Pakistan ka capital kya hai")
    assert ai.lock_free is True


def test_build_prompt_language_and_mode():
    system, user = build_prompt("q", "ur", "ask", [("T", "A")])
    assert "Urdu script" in system and "options below" in system and "[T]\nA" in system
    assert user == "<message>\nq\n</message>"
    assert "menu below" in build_prompt("q", "en", "none", [])[0]


def test_ai_class_handles_refusal_and_errors():
    class Msgs:
        def __init__(self, r=None, exc=None):
            self.r, self.exc, self.kw = r, exc, None

        def create(self, **kw):
            self.kw = kw
            if self.exc:
                raise self.exc
            return self.r

    ok = SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="thinking", thinking=""),
                                                          SimpleNamespace(type="text", text=" Salam ")])
    m = Msgs(ok)
    ai = AI(client=SimpleNamespace(beta=SimpleNamespace(messages=m)))
    assert ai.enabled and ai.answer("p") == "Salam"
    assert m.kw["model"] == "claude-opus-5-5" and m.kw["fallbacks"] == "default"
    refused = SimpleNamespace(stop_reason="refusal", content=[])
    assert AI(client=SimpleNamespace(beta=SimpleNamespace(messages=Msgs(refused)))).answer("p") is None
    boom = AI(client=SimpleNamespace(beta=SimpleNamespace(messages=Msgs(exc=RuntimeError("x")))))
    assert boom.answer("p") is None
    assert AI(api_key="").enabled is False


def test_settings_read_ai_key_and_model():
    s = Settings.from_env({"REHNUMA_AI_KEY": " k ", "REHNUMA_AI_MODEL": "claude-sonnet-5-5"})
    assert s.ai_key == "k" and s.ai_model == "claude-sonnet-5-5"
    assert Settings.from_env({}).ai_model == "claude-opus-5-5"


def test_ai_label_in_every_language():
    assert len(T["ai_label"]) == 4 and all(T["ai_label"])
