"""Core conversation logic, independent of WhatsApp so it can be tested and simulated."""
import re
from datetime import date, timedelta
from statistics import mean, pstdev
from typing import Callable

from . import safety
from .kb import KnowledgeBase, normalise
from .language import detect_language
from .messages import fmt_date, t
from .store import Store, hash_user

MENU_ORDER = ["periods_basics", "hygiene", "pain", "myths", "puberty", "postpartum", "wellbeing", "warning_signs", "about"]

CONSENT_WORDS = {"1", "yes", "haan", "han", "ha", "ji", "ji haan", "ok", "okay", "start", "shuru", "ہاں", "جی", "جی ہاں", "ٹھیک ہے"}
SKIP_WORDS = {"skip", "no", "nahi", "nahin", "نہیں", "اسکپ"}
MENU_WORDS = {"menu", "help", "madad", "مینو", "مدد", "hi", "hello", "hey", "salam", "assalam o alaikum",
              "assalamualaikum", "aoa", "السلام علیکم", "سلام"}
DELETE_WORDS = {"delete", "mitao", "mita do", "delete my data", "ڈیلیٹ", "مٹاؤ", "مٹا دو"}
PERIOD_WORDS = {"period", "period started", "period shuru", "period aa gaya", "mahwari shuru", "mahwari aa gayi",
                "aaj period", "ماہواری شروع", "ماہواری آ گئی", "پیریڈ"}
PERIOD_YESTERDAY = {"period kal", "kal period", "period started yesterday", "kal mahwari shuru", "کل ماہواری شروع"}
NEXT_WORDS = {"next", "next period", "agla period", "agli mahwari", "اگلی ماہواری", "اگلا پیریڈ"}

URDU_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _clean(text: str) -> str:
    return normalise(text).translate(URDU_DIGITS)


class Rehnuma:
    def __init__(self, kb: KnowledgeBase, store: Store, today: Callable[[], date] = date.today,
                 match_threshold: float = 0.42, suggest_threshold: float = 0.30):
        self.kb, self.store, self.today = kb, store, today
        self.match_threshold, self.suggest_threshold = match_threshold, suggest_threshold

    # public
    def handle(self, phone: str, text: str) -> str:
        user_hash = hash_user(phone)
        user = self.store.get_user(user_hash)
        cmd = _clean(text)
        is_command = cmd.isdigit() or cmd in (CONSENT_WORDS | SKIP_WORDS | MENU_WORDS | DELETE_WORDS |
                                              PERIOD_WORDS | PERIOD_YESTERDAY | NEXT_WORDS)
        lang = user["lang"] if (user and is_command) else detect_language(text, user["lang"] if user else "ru")
        if is_command and not user:
            lang = "ur" if detect_language(text) == "ur" else "ru"

        # 1. Safety always comes first, for everyone, before any other logic.
        flag = safety.check(text)
        if flag:
            if user:
                self.store.update_user(user_hash, lang=lang)
                self.store.log(self.store.get_user(user_hash), f"red_flag_{flag.kind}")
            return t(flag.kind, lang)

        # 2. New users see the welcome and consent message.
        if not user:
            self.store.create_user(user_hash, lang)
            return t("welcome", lang)

        # Only switch language on a real sentence; a single word like "Karachi" says little.
        if not is_command and (len(cmd.split()) >= 2 or lang == "ur") and user["state"] != "awaiting_district":
            self.store.update_user(user_hash, lang=lang)
        else:
            lang = user["lang"]
        user = self.store.get_user(user_hash)

        if cmd in DELETE_WORDS:
            self.store.delete_user(user_hash)
            return t("deleted", lang)

        if user["state"] == "awaiting_consent":
            if cmd in CONSENT_WORDS:
                self.store.update_user(user_hash, consent=1, state="awaiting_district")
                return t("ask_district", lang)
            return t("welcome", lang)

        if user["state"] == "awaiting_district":
            district = None if cmd in SKIP_WORDS else re.sub(r"\s+", " ", text.strip())[:40].title()
            self.store.update_user(user_hash, district=district, state="active")
            user = self.store.get_user(user_hash)
            self.store.log(user, "onboarded")
            return self._menu(user, lang)

        return self._active(user, text, cmd, lang)

    # helpers
    def _active(self, user, text: str, cmd: str, lang: str) -> str:
        uh = user["user_hash"]
        if cmd in MENU_WORDS:
            return self._menu(user, lang)
        if cmd in PERIOD_WORDS or cmd in PERIOD_YESTERDAY:
            start = self.today() - timedelta(days=1 if cmd in PERIOD_YESTERDAY else 0)
            self.store.add_period(uh, start)
            self.store.log(user, "cycle_logged")
            reply = t("period_logged", lang, date=fmt_date(start, lang))
            if self._irregular(uh):
                reply += "\n\n" + t("irregular_cycle", lang)
            return reply
        if cmd in NEXT_WORDS:
            self.store.log(user, "cycle_predicted")
            return self._predict(uh, lang)
        if cmd.isdigit():
            n = int(cmd)
            options = self.store.pending_options(user)
            if options and 1 <= n <= len(options):
                return self._answer(user, options[n - 1], lang, score=1.0, via="menu")
            if 1 <= n <= len(MENU_ORDER):
                return self._topic(user, MENU_ORDER[n - 1], lang)
            return self._menu(user, lang)

        matches = self.kb.search(text)
        if matches and matches[0].score >= self.match_threshold:
            return self._answer(user, matches[0].entry_id, lang, score=matches[0].score, via="search")

        self.store.log_unmatched(user, text)
        self.store.log(user, "unmatched", score=matches[0].score if matches else 0.0)
        reply = t("no_match", lang)
        suggestions = [m.entry_id for m in matches if m.score >= self.suggest_threshold]
        if suggestions:
            self.store.update_user(uh, pending_options=suggestions)
            lines = [f"{i}. {self.kb.question(eid, lang)}" for i, eid in enumerate(suggestions, 1)]
            reply += "\n\n" + t("did_you_mean", lang) + "\n" + "\n".join(lines)
        else:
            self.store.update_user(uh, pending_options=None)
            reply += "\n\n" + t("footer", lang)
        return reply

    def _answer(self, user, entry_id: str, lang: str, score: float, via: str) -> str:
        entry = self.kb.entries[entry_id]
        self.store.update_user(user["user_hash"], pending_options=None)
        self.store.log(user, f"answer_{via}", entry_id=entry_id, category=entry["category"], score=score)
        return self.kb.answer(entry_id, lang) + "\n\n" + t("footer", lang)

    def _menu(self, user, lang: str) -> str:
        self.store.update_user(user["user_hash"], pending_options=None)
        lines = [f"{i}. {self.kb.category_name(c, lang)}" for i, c in enumerate(MENU_ORDER, 1)]
        return t("menu_intro", lang) + "\n" + "\n".join(lines) + "\n\n" + t("menu_tools", lang)

    def _topic(self, user, category: str, lang: str) -> str:
        ids = self.kb.entries_in(category)
        self.store.update_user(user["user_hash"], pending_options=ids)
        self.store.log(user, "topic_opened", category=category)
        lines = [f"{i}. {self.kb.question(eid, lang)}" for i, eid in enumerate(ids, 1)]
        return t("topic_intro", lang, topic=self.kb.category_name(category, lang)) + "\n" + "\n".join(lines)

    def _cycle_lengths(self, user_hash: str) -> list[int]:
        starts = self.store.periods(user_hash)
        diffs = [(b - a).days for a, b in zip(starts, starts[1:])]
        return [d for d in diffs if 10 <= d <= 90]

    def _irregular(self, user_hash: str) -> bool:
        return any(d < 21 or d > 35 for d in self._cycle_lengths(user_hash)[-3:])

    def _predict(self, user_hash: str, lang: str) -> str:
        starts = self.store.periods(user_hash)
        if not starts:
            return t("no_cycle_data", lang)
        lengths = self._cycle_lengths(user_hash)[-6:]
        avg = round(mean(lengths)) if lengths else 28
        spread = 3 if len(lengths) < 2 or pstdev(lengths) <= 3 else 5
        nxt = starts[-1] + timedelta(days=avg)
        while nxt + timedelta(days=spread) < self.today():
            nxt += timedelta(days=avg)
        reply = t("next_period", lang, date=fmt_date(nxt, lang),
                  start=fmt_date(nxt - timedelta(days=spread), lang), end=fmt_date(nxt + timedelta(days=spread), lang))
        if self._irregular(user_hash):
            reply += "\n\n" + t("irregular_cycle", lang)
        return reply
