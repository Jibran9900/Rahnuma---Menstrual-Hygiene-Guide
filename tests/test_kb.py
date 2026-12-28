import json

import pytest

from rehnuma.danger import SIGN_KEYS
from rehnuma.kb import FALLBACK_DANGER, KB
from rehnuma.lang import LANGS


def test_every_entry_has_all_four_languages(kb):
    for e in kb.entries:
        for lang in LANGS:
            assert e.answers.get(lang), f"{e.id} is missing {lang}"


def test_every_danger_sign_has_a_message(kb):
    for key in SIGN_KEYS:
        assert f"danger_{key}" in kb.by_id
    assert "danger_common" in kb.by_id


def test_danger_message_includes_1122(kb):
    for lang in LANGS:
        assert "1122" in kb.danger_text("preg_bleed", lang)


@pytest.mark.parametrize("q,expected", [
    ("period mein dard", "p_pain"),
    ("Is period pain normal?", "p_pain"),
    ("پیریڈ میں نہانا چاہیے؟", "p_bathing"),
    ("mahwari mein nahana chahiye?", "p_bathing"),
    ("How often should I change my pad?", "p_pad_change"),
    ("حمل میں کیا کھاؤں؟", "g_food"),
    ("حيض ۾ سور", "p_pain"),
    ("delivery ke baad kitne din khoon aata hai", "a_lochia"),
    ("doodh kam aata hai", "a_breastfeed"),
    ("chilla mein kya karein", "a_forty_days"),
    ("pad kahan milega", "p_where_pads"),
    ("teen mahine se period nahi aaya", "p_see_doctor"),
])
def test_matching(kb, q, expected):
    e, _ = kb.match(q)
    assert e is not None and e.id == expected


def test_off_topic_is_not_matched(kb):
    assert kb.match("cricket score kya hai")[0] is None


def test_approved_only_refuses_to_start_without_approvals(kb_copy):
    with pytest.raises(RuntimeError, match="No approved entries"):
        KB.load(str(kb_copy), approved_only=True)


def test_approval_breaks_when_answer_is_edited(kb_copy):
    kb = KB.load(str(kb_copy))
    e = kb.by_id["p_pain"]
    e.review = {"status": "Approved", "comment": "", "reviewed_hash": e.content_hash()}
    kb.save()
    kb2 = KB.load(str(kb_copy), approved_only=True)
    assert kb2.match("period mein dard")[0].id == "p_pain"
    assert kb2.match("pad kahan milega")[0] is None  # not approved, never sent
    raw = json.loads(kb_copy.read_text(encoding="utf-8"))
    for item in raw["entries"]:
        if item["id"] == "p_pain":
            item["answers"]["en"] += " Edited."
    kb_copy.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(RuntimeError):
        KB.load(str(kb_copy), approved_only=True)


def test_unapproved_danger_falls_back_to_safe_message(kb_copy):
    kb = KB.load(str(kb_copy))
    e = kb.by_id["p_pain"]
    e.review = {"status": "Approved", "comment": "", "reviewed_hash": e.content_hash()}
    kb.save()
    kb2 = KB.load(str(kb_copy), approved_only=True)
    assert kb2.danger_text("fits", "ro") == FALLBACK_DANGER["ro"]
