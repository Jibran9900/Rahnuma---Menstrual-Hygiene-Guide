"""Knowledge base: doctor reviewed answers in four languages, and the matcher that picks one.

Each entry's review.reviewed_hash records exactly which wording the doctor approved. If anyone edits an
answer afterwards, the hash no longer matches and the entry counts as unapproved until it is reviewed again.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

from .lang import LANGS, normalize, tokens

MATCH_THRESHOLD = 0.34   # below this: no answer
SURE_THRESHOLD = 0.45    # from MATCH_THRESHOLD up to this: ask which topic she means
STRONG_THRESHOLD = 0.6   # a single telling word only decides an answer above this
# Words too common to decide a topic on their own: "ungli mein dard" must not get the period pain answer.
GENERIC = {"dard", "drd", "pain", "masla", "problem", "takleef", "taklif", "aati", "aata", "aate", "nahi", "kam", "zyada",
           "baad", "din", "kitne", "kitni", "kaise", "kab", "hota", "hoti", "hai", "ho", "raha", "rahi", "mujhe", "kya",
           "درد", "تکلیف", "مسئلہ", "نہیں", "کم", "زیادہ", "بعد", "دن", "کیسے", "کب"}

STAGES = ("periods", "pregnancy", "after")
# Plain "delivery" can be about the coming birth ("delivery ki tayyari"), so after-birth needs "after" in some form.
AFTER_BIRTH = re.compile(r"\b(delivery|dilivery|zachgi|paidaish|operation|c section|birth|bach\w*)\s+(ke|k|kay)\s+baad\b|"
                         r"\bafter (the )?(delivery|birth|baby)\b|\bgave birth\b|\bsince (the )?birth\b|\bbach\w* (hua|huwa|paida hua)\b|"
                         r"زچگی|(ڈلیوری|پیدائش|بچے) کے بعد|ڄمڻ کان پوءِ")


def _stage(text: str) -> str | None:
    """The stage of life a message is about, when it says so: after birth, pregnancy or periods."""
    from .danger import PERIOD_CTX, PREG
    t = normalize(text)
    found = [name for name, rx in (("after", AFTER_BIRTH), ("pregnancy", PREG), ("periods", PERIOD_CTX)) if rx.search(t)]
    return found[0] if len(found) == 1 else None  # "period late hai, kya pregnant hoon" names two: no preference


# Topics that are not answers to questions: course lessons ("lesson:<course>") and the mood check ("mood").
# They are reviewed like every other entry but never picked by the matcher.
def is_qa(e: "Entry") -> bool:
    return not e.urgent and e.topic != "mood" and not e.topic.startswith("lesson:")


# Used only if a danger message has not been approved yet while REHNUMA_APPROVED_ONLY=1.
# Deliberately minimal: go to hospital, call for help.
FALLBACK_DANGER = {
    "ro": "🚨 Foran qareebi hospital jaayein, intezar na karein. Ambulance: 1122 ya Edhi 115.",
    "ur": "🚨 فوراً قریبی ہسپتال جائیں، انتظار نہ کریں۔ ایمبولینس: 1122 یا ایدھی 115۔",
    "sd": "🚨 فوري طور ويجهي اسپتال وڃو، انتظار نه ڪريو. ايمبولينس: 1122 يا ايڌي 115.",
    "en": "🚨 Go to the nearest hospital now. Do not wait. Ambulance: 1122 or Edhi 115.",
}
FALLBACK_SAME_DAY = {
    "ro": "⚠️ Aaj hi doctor ya LHW ko dikhayein. Agar halat bigre to foran hospital jaayein: 1122 ya Edhi 115.",
    "ur": "⚠️ آج ہی ڈاکٹر یا ایل ایچ ڈبلیو کو دکھائیں۔ اگر حالت بگڑے تو فوراً ہسپتال جائیں: 1122 یا ایدھی 115۔",
    "sd": "⚠️ اڄ ئي ڊاڪٽر يا ايل ايڇ ڊبليو کي ڏيکاريو. جيڪڏهن حالت خراب ٿئي ته فوري اسپتال وڃو: 1122 يا ايڌي 115.",
    "en": "⚠️ See a doctor or Lady Health Worker today. If it gets worse, go to hospital now: 1122 or Edhi 115.",
}
FALLBACK_SUPPORT = {
    "ro": "Aap akeli nahi hain 💗 Foran khatra ho to Police 15 ya 1122 par call karein.",
    "ur": "آپ اکیلی نہیں ہیں 💗 فوراً خطرہ ہو تو پولیس 15 یا 1122 پر کال کریں۔",
    "sd": "توهان اڪيلا ناهيو 💗 فوري خطرو هجي ته پوليس 15 يا 1122 تي ڪال ڪريو.",
    "en": "You are not alone 💗 If you are in danger now, call Police 15 or 1122.",
}


@dataclass
class Entry:
    id: str
    topic: str
    answers: dict[str, str]
    questions: dict[str, list[str]] = field(default_factory=dict)
    keywords: list[str] = field(default_factory=list)
    title: dict[str, str] = field(default_factory=dict)
    card: str | None = None
    urgent: bool = False
    review: dict = field(default_factory=lambda: {"status": "Pending", "comment": "", "reviewed_hash": ""})

    def content_hash(self) -> str:
        blob = json.dumps({k: self.answers.get(k, "") for k in LANGS}, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:16]

    @property
    def status(self) -> str:
        return self.review.get("status", "Pending")

    def approved(self) -> bool:
        return self.status == "Approved" and self.review.get("reviewed_hash") == self.content_hash()

    def answer(self, lang: str) -> str:
        for code in (lang, "ro", "en"):
            if self.answers.get(code):
                return self.answers[code]
        return next(iter(self.answers.values()), "")

    def label(self, lang: str) -> str:
        return self.title.get(lang) or self.title.get("ro") or self.id

    def to_json(self) -> dict:
        return {"id": self.id, "topic": self.topic, "urgent": self.urgent, "card": self.card, "title": self.title,
                "questions": self.questions, "keywords": self.keywords, "answers": self.answers, "review": self.review}


class KB:
    def __init__(self, entries: list[Entry], approved_only: bool = False, path: str | None = None):
        self.entries = entries
        self.by_id = {e.id: e for e in entries}
        self.approved_only = approved_only
        self.path = path
        if approved_only and not any(e.approved() for e in entries if is_qa(e)):
            raise RuntimeError("No approved entries: import the doctor's review sheet first, or set REHNUMA_APPROVED_ONLY=0")
        self._index()

    @classmethod
    def load(cls, path: str, approved_only: bool = False) -> "KB":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        items = raw["entries"] if isinstance(raw, dict) else raw
        return cls([Entry(**e) for e in items], approved_only, path)

    def save(self, path: str | None = None) -> None:
        out = {"_about": "Rehnuma knowledge base. Edit answers here, then run tools/export_review_sheet.py for doctor review.",
               "entries": [e.to_json() for e in self.entries]}
        Path(path or self.path).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def usable(self, e: Entry) -> bool:
        return e.approved() if self.approved_only else True

    def _index(self) -> None:
        self._docs: list[tuple[Entry, set[str], str]] = []
        df: dict[str, int] = {}
        for e in self.entries:
            if not is_qa(e):
                continue
            phrases = [q for qs in e.questions.values() for q in qs] + list(e.title.values())
            for q in phrases:
                toks = set(tokens(q))
                if toks:
                    self._docs.append((e, toks, normalize(q)))
            for t in {t for q in phrases for t in tokens(q)} | {t for k in e.keywords for t in tokens(k)}:
                df[t] = df.get(t, 0) + 1
        n = max(1, sum(1 for e in self.entries if is_qa(e)))
        self._idf = {t: math.log(1 + n / c) for t, c in df.items()}
        self._kw = {e.id: [set(tokens(k)) for k in e.keywords if tokens(k)] for e in self.entries}
        self._vocab = {e.id: {t for q in [q for qs in e.questions.values() for q in qs] + list(e.title.values()) + e.keywords
                              for t in tokens(q)} for e in self.entries}

    def _w(self, t: str) -> float:
        return self._idf.get(t, math.log(1 + len(self.entries)))

    def match(self, text: str) -> tuple[Entry | None, float]:
        """The answer to send, or None. Only confident matches; see decide() for the in between case."""
        status, entries, score = self.decide(text)
        return (entries[0], score) if status == "sure" else (None, score)

    def decide(self, text: str) -> tuple[str, list[Entry], float]:
        """('sure', [entry], score), ('ask', [up to 3 candidates], score) or ('none', [], score)."""
        best = self._scores(text)
        if not best:
            return "none", [], 0.0
        stage = _stage(text)
        if stage:
            # "hamal mein pet dard" must not get the period pain answer: answers from another stage of life are only
            # offered as options, never sent unasked.
            for eid in best:
                if self.by_id[eid].topic in STAGES and self.by_id[eid].topic != stage:
                    best[eid] = min(best[eid], SURE_THRESHOLD - 0.01) * 0.9
        ranked = sorted(best, key=best.get, reverse=True)
        top = best[ranked[0]]
        q = set(tokens(text))
        unknown = {w for w in q if w not in self._idf and w not in GENERIC and len(w) > 2}
        entry_toks = self._vocab.get(ranked[0], set())
        specific = {w for w in q & entry_toks if w not in GENERIC}
        if top < MATCH_THRESHOLD or (unknown and not specific):
            return "none", [], top  # e.g. "ungli mein dard": only "dard" is shared
        # Sure only when the match rests on more than one telling word, or the wording is very close to a known
        # question. One shared word ("neend" in "mujhe neend nahi aati") is not enough to send an answer unasked.
        # A word the knowledge base has never seen ("sex" in "can I have sex during pregnancy") may change the meaning,
        # so then only a very close wording is sent unasked; otherwise she is asked which topic she means.
        if top >= SURE_THRESHOLD and specific and (len(specific) >= 2 or top >= STRONG_THRESHOLD) and \
                (not unknown or top >= STRONG_THRESHOLD):
            return "sure", [self.by_id[ranked[0]]], top
        cands = [self.by_id[i] for i in ranked[:3] if best[i] >= MATCH_THRESHOLD * 0.75]
        return "ask", cands, top

    def _scores(self, text: str) -> dict[str, float]:
        q = set(tokens(text))
        if not q:
            return {}
        qn = normalize(text)
        best: dict[str, float] = {}
        for e, toks, phrase in self._docs:
            if not self.usable(e):
                continue
            inter = sum(self._w(t) for t in q & toks)
            union = sum(self._w(t) for t in q | toks)
            overlap = inter / union if union else 0.0
            ratio = SequenceMatcher(None, qn, phrase).ratio()
            score = 0.7 * overlap + 0.3 * ratio
            if score > best.get(e.id, 0):
                best[e.id] = score
        for eid in list(best):
            hits = sum(1 for kw in self._kw.get(eid, []) if kw <= q)
            best[eid] += min(0.3, 0.12 * hits)
        for e in self.entries:
            if not is_qa(e) or e.id in best or not self.usable(e):
                continue
            hits = sum(1 for kw in self._kw.get(e.id, []) if kw <= q)
            if hits:
                best[e.id] = min(0.3, 0.12 * hits)
        return best

    def closest(self, text: str, n: int = 4) -> list[Entry]:
        """The usable question-and-answer entries nearest to a message, best first (grounding for AI replies)."""
        best = self._scores(text)
        return [self.by_id[i] for i in sorted(best, key=best.get, reverse=True)[:n]]

    def keywords_only(self, text: str) -> str:
        """The words of a message that the knowledge base already uses, for the unanswered report. Names, places and
        anything else she wrote are dropped."""
        seen: list[str] = []
        for w in tokens(text):
            if (w in self._idf or w in GENERIC) and w not in seen:
                seen.append(w)
        return " ".join(seen[:12])

    def topic(self, topic: str) -> list[Entry]:
        return [e for e in self.entries if e.topic == topic and not e.urgent and self.usable(e)]

    def course(self, name: str) -> list[Entry]:
        """The usable lessons of a course, in file order."""
        return [e for e in self.entries if e.topic == f"lesson:{name}" and self.usable(e)]

    def all_usable(self, ids: list[str]) -> bool:
        return all(i in self.by_id and self.usable(self.by_id[i]) for i in ids)

    def danger_text(self, key: str, lang: str) -> str:
        """Sign specific first line plus the common action message. Falls back to a minimal safe message.
        Same day signs (danger.SAME_DAY) and support signs (danger.SUPPORT) have a message of their own, with no
        "go to hospital now" block after it."""
        from .danger import SAME_DAY, SUPPORT
        common = self.by_id.get("danger_common")
        line = self.by_id.get(f"danger_{key}")
        if key in SAME_DAY or key in SUPPORT:
            if line and self.usable(line):
                return line.answer(lang)
            table = FALLBACK_SAME_DAY if key in SAME_DAY else FALLBACK_SUPPORT if key != "selfharm" else FALLBACK_DANGER
            return table.get(lang, table["en"])
        if common and self.usable(common):
            first = line.answer(lang) + "\n\n" if line and self.usable(line) else ""
            return first + common.answer(lang)
        return FALLBACK_DANGER.get(lang, FALLBACK_DANGER["en"])

    def counts(self) -> dict[str, int]:
        c = {"entries": len(self.entries), "approved": 0, "needs_change": 0, "pending": 0, "urgent": 0, "urgent_approved": 0}
        for e in self.entries:
            if e.approved():
                c["approved"] += 1
            elif e.status == "Needs change":
                c["needs_change"] += 1
            else:
                c["pending"] += 1
            if e.urgent:
                c["urgent"] += 1
                c["urgent_approved"] += int(e.approved())
        return c
