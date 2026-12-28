"""The conversation. One call per incoming message: engine.handle(phone, Inbound) -> list of replies.

Order of checks for every message:
  1. danger signs (always first, even before consent)
  2. commands that work anywhere (MENU, DELETE, LANG, PERIOD, NEXT, BACHAT, AGENT, ...)
  3. the step she is in (district, due date, amount, quantity, hospital bag)
  4. a tapped button or a typed option number
  5. agents' sales notes, then the doctor reviewed knowledge base
"""
from __future__ import annotations

import json
import math
import random
import re
import threading
import time
from collections import defaultdict, deque
from datetime import date, datetime, timedelta, timezone
from difflib import get_close_matches
from pathlib import Path
from zoneinfo import ZoneInfo

from . import danger
from .geo import PLACES, country_of
from .agent import parse_sales
from .config import Settings
from .db import DB
from .ids import user_id
from .kb import KB, Entry
from .lang import LANG_NAMES, LANGS, detect, normalize, parse_date, to_int
from .ai import build_prompt, is_off_topic
from .replies import AIAnswer, Image, Inbound, Options, Text
from .texts import t

PK = ZoneInfo("Asia/Karachi")
MAX_WRONG_CODES = 5  # per person per 24 hours, for agent codes and top up codes
CARD_KEYS = ("bleed", "head", "swell", "fever", "baby", "water")
CARD_SIGN = {"bleed": "heavy_bleed", "head": "head", "swell": "swell", "fever": "fever", "baby": "baby", "water": "water"}
YES_WORDS = {"haan", "han", "ha", "yes", "y", "ji", "jee", "ok", "okay", "theek", "theek hai", "ہاں", "جی", "ہاں جی", "ٹھیک", "ہا"}
COURSES = ("pehla", "maabeti", "sukoon", "paisa")
COURSE_ROW = {"pehla": "d_pehla", "maabeti": "d_maabeti", "sukoon": "d_sukoon", "paisa": "d_paisa"}
MOOD_IDS = ["mood_q1", "mood_q2", "mood_q3", "mood_low", "mood_mid"]
MOOD_MID = 3            # PHQ-2 style: items 1 and 2 scored 0 to 3; 3 or more suggests getting support
FIXED_GOALS = ("buffer", "school", "pads")   # weekly amount for 26 weeks; "birth" is worked out from the due date
NO_WORDS = {"nahi", "nai", "no", "n", "na", "نہیں", "نہ", "ناں"}
HELLO = re.compile(r"^(salam|salaam|slam|assalam|asalam|aoa|hello|hi|hey|سلام|السلام|اسلام)\b")
WHOLE_COMMANDS = {
    "menu": {"menu", "menue", "manu", "main menu", "مینیو", "مینو", "start", "help", "madad", "مدد", "shuru"},
    "delete": {"delete", "ڈیلیٹ", "ڊلیٽ", "delete data", "data delete", "mitao", "mitaao", "sab mitao",
               "data mitao", "delete my data", "مٹاؤ", "مٹاو", "سب مٹاؤ", "ڈیٹا مٹاؤ", "ڊاهيو"},
    "lang": {"lang", "language", "zaban", "zuban", "زبان", "ٻولی"},
    "period": {"period", "پیریڈ", "ماہواری"},
    "next": {"next", "agla", "agla period", "اگلا", "اگلی", "ایندڑ"},
    "bachat": {"bachat", "بچت", "savings", "saving"},
    "shop": {"pads", "pad", "order", "kamfit", "neatex", "کیمفٹ", "نیٹیکس", "shop"},
    "show": {"dikhao", "show", "دکھاو", "دکھاؤ", "ڏیکاریو", "balance"},
    "cards": {"cards", "card", "tasveer", "تصویر", "تصویریں"},
    "orders": {"orders", "order list"},
    "sukoon": {"sukoon", "sakoon", "sukun", "سکون", "سڪون", "mood", "mood check", "sukoon check"},
    "sabaq": {"sabaq", "sabak", "lesson", "lessons", "course", "courses", "سبق"},
    "back": {"back", "go back", "wapas", "wapis", "peeche", "pichhe", "pichay", "واپس", "پیچھے", "پوئتي"},
}
WHOLE_COMMANDS = {k: {normalize(w) for w in v} for k, v in WHOLE_COMMANDS.items()}
# Everyday words that are not questions: answered kindly, never with "no answer", and not counted as unanswered.
SMALL_TALK = {
    "st_thanks": {"shukriya", "shukria", "shukriyah", "shukrya", "thanks", "thank you", "thankyou", "thank u", "thanx", "thx",
                  "ty", "jazakallah", "jazak allah", "jazakallah khair", "meherbani", "mehrbani", "bohat shukriya",
                  "bahut shukriya", "thanks a lot", "شکریہ", "بہت شکریہ", "مہربانی", "جزاک اللہ", "مهرباني", "ٿورا", "ٿورائتو"},
    "st_ok": {"ok", "okay", "okk", "okey", "k", "acha", "achha", "accha", "acha ji", "theek", "theek hai", "thik", "thik hai",
              "theek he", "ji", "jee", "g", "ji theek", "jee theek hai", "hmm", "hm", "alright", "fine", "good", "nice",
              "great", "ٹھیک", "ٹھیک ہے", "اچھا", "جی", "جی ٹھیک ہے", "ٺيڪ", "ٺيڪ آهي", "ok ji", "ok thanks"},
    "st_bye": {"bye", "bye bye", "goodbye", "khuda hafiz", "khudahafiz", "khuda hafeez", "allah hafiz", "allahhafiz",
               "allah hafeez", "ok bye", "خدا حافظ", "اللہ حافظ", "الله حافظ"},
}
SMALL_TALK = {k: {normalize(w) for w in v} for k, v in SMALL_TALK.items()}
DISTRICTS = ["Karachi", "Hyderabad", "Thatta", "Sujawal", "Badin", "Larkana", "Sukkur", "Mirpurkhas", "Tharparkar", "Jamshoro",
             "Matiari", "Tando Allahyar", "Tando Muhammad Khan", "Sanghar", "Shaheed Benazirabad", "Dadu", "Khairpur",
             "Ghotki", "Shikarpur", "Jacobabad", "Kashmore", "Qambar Shahdadkot", "Umerkot", "Naushahro Feroze",
             "Lahore", "Islamabad", "Rawalpindi", "Quetta", "Peshawar", "Multan", "Faisalabad"]
DISTRICT_URDU = {"کراچی": "Karachi", "حیدراباد": "Hyderabad", "ٹھٹھہ": "Thatta", "ٺٽو": "Thatta", "سجاول": "Sujawal",
                 "بدین": "Badin", "لاڑکانہ": "Larkana", "لاڙکاڻو": "Larkana", "سکھر": "Sukkur", "میرپور خاص": "Mirpurkhas",
                 "میرپورخاص": "Mirpurkhas", "تھرپارکر": "Tharparkar", "جامشورو": "Jamshoro", "مٹیاری": "Matiari",
                 "سانگھڑ": "Sanghar", "نوابشاہ": "Shaheed Benazirabad", "دادو": "Dadu", "خیرپور": "Khairpur",
                 "گھوٹکی": "Ghotki", "شکارپور": "Shikarpur", "جیکب اباد": "Jacobabad", "عمرکوٹ": "Umerkot",
                 "لاہور": "Lahore", "اسلام اباد": "Islamabad", "راولپنڈی": "Rawalpindi", "کوئٹہ": "Quetta",
                 "پشاور": "Peshawar", "ملتان": "Multan"}
DISTRICTS += [p for p in PLACES if p not in DISTRICTS]  # other cities the dashboard map knows


def fmt(n: int) -> str:
    return f"PKR {int(n):,}"


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class Engine:
    def __init__(self, settings: Settings, db: DB, kb: KB, wallet, products: dict | None = None,
                 costs: dict | None = None, today=None, rng: random.Random | None = None, ai=None):
        self.s, self.db, self.kb, self.wallet = settings, db, kb, wallet
        self.ai = ai if ai is not None and getattr(ai, "enabled", False) else None
        self.products = products if products is not None else load_json(settings.products_path)["products"]
        self.costs = costs if costs is not None else load_json(settings.costs_path)
        self.today = today or (lambda: datetime.now(PK).date())
        self.rng = rng or random.SystemRandom()
        self.lock = threading.RLock()
        self._recent: dict[str, deque] = defaultdict(deque)   # message times per woman, kept in memory only
        self._warned: dict[str, float] = {}

    # entry points
    def uid(self, phone: str) -> str:
        return user_id(phone, self.s.salt)

    def lang_of(self, phone: str) -> str:
        u = self.db.get_user(self.uid(phone))
        return u["lang"] if u else "ro"

    def handle(self, phone: str, msg: Inbound | str) -> list:
        if isinstance(msg, str):
            msg = Inbound(text=msg)
        if self._wants_safety_check(msg):
            # Second danger check beside the rules (the 2.1 review): the AI is asked only for a sign key, and the reply is
            # still the fixed, doctor vetted message. Runs outside the lock so a slow call never holds up other women.
            msg.ai_sign = self.ai.check(msg.text)
        with self.lock:
            over = self._over_limit(self.uid(phone))
            if over:
                return self._limited(phone, msg)
            out = self._handle(phone, msg)
        return self._resolve_ai(out)

    def _wants_safety_check(self, msg: Inbound) -> bool:
        text = (msg.text or "").strip()
        return bool(self.ai and not getattr(self.ai, "defer", False) and hasattr(self.ai, "check") and not msg.choice
                    and msg.kind in ("text", "voice") and len(text) >= 12 and len(text.split()) >= 3
                    and not danger.detect(text))

    def _resolve_ai(self, out: list) -> list:
        """AI replies are fetched here, outside the lock, so one slow answer never holds up other women."""
        if not any(isinstance(r, AIAnswer) for r in out) or getattr(self.ai, "defer", False):
            return out
        done: list = []
        for r in out:
            if not isinstance(r, AIAnswer):
                done.append(r)
                continue
            text = self.ai.answer(r.prompt, system=r.system) if self.ai else None
            if is_off_topic(text):
                done.extend(r.off_topic or r.fallback)
            else:
                done.extend([Text(text + "\n\n" + r.label)] if text else r.fallback)
        return done

    # per person limit, so one phone cannot flood the bot (danger signs are still answered)
    def _over_limit(self, uid: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        q = self._recent[uid]
        while q and now - q[0] > 86400:
            q.popleft()
        last_minute = sum(1 for x in q if now - x <= 60)
        if last_minute >= self.s.rate_per_minute or len(q) >= self.s.rate_per_day:
            return True
        q.append(now)
        return False

    def _limited(self, phone: str, msg: Inbound) -> list:
        u = self.db.get_user(self.uid(phone))
        lang = u["lang"] if u else (detect(msg.text or "") or "ro")
        sign = danger.detect(msg.text) if msg.text else None
        if sign:
            return self._danger(sign, lang)
        uid = self.uid(phone)
        if time.time() - self._warned.get(uid, 0) > 600:
            self._warned[uid] = time.time()
            return [Text(t("slow_down", lang))]
        return []

    def _handle(self, phone: str, msg: Inbound) -> list:
        uid = self.uid(phone)
        u = self.db.get_user(uid)
        text = (msg.text or "").strip()
        norm = normalize(text)
        lang = u["lang"] if u else (detect(text) or "ro")
        if msg.kind == "voice_failed":
            return [Text(t("voice_unavailable", lang))]
        if msg.kind == "unsupported":
            return [Text(t("unsupported", lang))]
        m = re.fullmatch(r"top ?up (rb\d{4,14}) (\d{1,7})", norm)
        if m:  # family top up works from any phone, no account needed
            return self._topup(uid, lang, m.group(1).upper(), int(m.group(2)))
        guess = detect(text) if text and not msg.choice and not norm.isdigit() else None
        if u is None:
            u = self.db.new_user(uid, guess or "ro", country_of(phone))
            u["state"] = "consent"
        if not u["consent"]:
            return self._consent(u, msg, text, norm, guess)
        if guess and not u["lang_locked"]:
            u["lang"] = guess
        u["last_seen"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if not u.get("country"):
            u["country"] = country_of(phone)
        self.db.add_visit(uid, self.today().isoformat(), u["district"], u["country"], u["lang"])
        opts = u["data"].pop("opts", [])
        out = self._route(u, msg, text, norm, opts)
        if out and not u.get("_deleted") and not any(isinstance(r, (Options, AIAnswer)) for r in out):
            out.append(self._nav(u))  # every reply leaves a way back
        if not u.get("_deleted"):
            self.db.save_user(u)
        return out

    # consent
    def _consent(self, u: dict, msg: Inbound, text: str, norm: str, guess: str | None) -> list:
        choice = msg.choice
        if not choice and (norm in YES_WORDS or norm == "1"):
            choice = "c:yes"
        elif not choice and (norm in NO_WORDS or norm == "2"):
            choice = "c:no"
        if guess:
            u["lang"] = guess
        L = u["lang"]
        if choice == "c:yes":
            u["consent"], u["state"] = 1, "district"
            self.db.save_user(u)
            return [Text(t("ask_district", L))]
        if choice == "c:no":
            self.db.delete_user(u["uid"])
            return [Text(t("declined", L))]
        out = []
        sign = danger.detect(text) if text else None
        if sign:
            out += self._danger(sign, L)
        body = t("welcome", L)
        if self.ai:  # tell her before she agrees that some replies come from an outside AI service
            head, _, ask = body.rpartition("\n\n")
            body = head + "\n\n" + t("welcome_ai", L) + "\n\n" + ask
        out.append(self._opt(u, body, [("c:yes", t("yes_start", L)), ("c:no", t("no", L))]))
        self.db.save_user(u)
        return out

    # routing
    def _route(self, u: dict, msg: Inbound, text: str, norm: str, opts: list) -> list:
        L = u["lang"]
        if msg.choice:
            return self._choice(u, msg.choice)
        if not text:
            return [self._menu(u)]
        sign = danger.detect(text)
        source = "rules"
        if not sign and msg.ai_sign in danger.SIGN_KEYS:
            sign, source = danger.Sign(msg.ai_sign, danger.CARDS.get(msg.ai_sign)), "ai"
        if sign:
            self.db.add_event(u["uid"], u["district"], "danger" if source == "rules" else "danger_ai", sign.key, L)
            return self._danger(sign, L)
        r = self._command(u, norm)
        if r is not None:
            return r
        r = self._state_input(u, text, norm, opts)
        if r is not None:
            return r
        cid = self._typed_choice(norm, opts)
        if cid:
            return self._choice(u, cid)
        if norm.isdigit():
            return [self._menu(u)]
        if not norm:
            return [self._menu(u)] if "?" in text else [Text(t("st_ok", L))]  # only emoji or "?"
        talk = self._small_talk(norm)
        if talk:
            return [Text(t(talk, L))]
        if u["role"] == "agent":
            return self._sales_note(u, text, msg.kind == "voice")
        return self._question(u, text)

    @staticmethod
    def _small_talk(norm: str) -> str | None:
        """'shukriya', 'ok ji', 'khuda hafiz': the key of a short kind reply."""
        for key, words in SMALL_TALK.items():
            if norm in words:
                return key
        return None

    def _typed_choice(self, norm: str, opts: list) -> str | None:
        if not opts:
            return None
        if norm.isdigit() and 1 <= int(norm) <= len(opts):
            return opts[int(norm) - 1][0]
        for cid, title in opts:
            if normalize(title) == norm:
                return cid
        if norm in YES_WORDS:
            return next((cid for cid, _ in opts if cid.endswith(":yes")), None)
        if norm in NO_WORDS:
            return next((cid for cid, _ in opts if cid.endswith(":no")), None)
        return None

    def _command(self, u: dict, norm: str) -> list | None:
        L = u["lang"]
        is_cmd = lambda name: norm in WHOLE_COMMANDS[name]  # noqa: E731
        if HELLO.match(norm) and len(norm.split()) <= 4:
            return [self._menu(u)]
        if is_cmd("menu"):
            u["state"] = ""
            return [self._menu(u)]
        if is_cmd("back"):
            return self._back(u)
        if is_cmd("delete"):
            return [self._opt(u, t("delete_confirm", L), [("del:yes", t("delete_yes", L)), ("del:no", t("no", L))])]
        if is_cmd("lang"):
            return [self._lang_menu(u)]
        if is_cmd("period"):
            return self._log_period(u, self.today())
        m = re.fullmatch(r"(period|پیریڈ|ماہواری) (.+)", norm)
        if m:
            d = parse_date(m.group(2), self.today())
            if d and d <= self.today():
                return self._log_period(u, d)  # otherwise it is a question about periods
        if is_cmd("next"):
            return self._next_period(u)
        if is_cmd("bachat"):
            u["state"] = ""
            return self._bachat(u)
        if is_cmd("cards"):
            return self._cards(u)
        if is_cmd("sukoon"):
            return self._mood_start(u)
        if is_cmd("sabaq"):
            return self._courses(u)
        if is_cmd("show"):
            return [Text(t("show", L, amt=fmt(self.wallet.balance(u["uid"]))))]
        m = re.fullmatch(r"agent ?(\w{3,24})", norm)
        if m:
            return self._agent_on(u, m.group(1).upper())
        if u["role"] == "agent":
            m = re.fullmatch(r"done (r\d{4,14})", norm)
            if m:
                return self._order_done(u, m.group(1).upper())
            if is_cmd("orders") or norm == "order":
                return self._open_orders(u)
        if is_cmd("shop"):
            u["state"] = ""
            return self._shop(u)
        return None

    def _state_input(self, u: dict, text: str, norm: str, opts: list) -> list | None:
        state, L = u.get("state") or "", u["lang"]
        if not state:
            return None
        n = to_int(text)
        wordy = len(re.findall(r"[^\W\d_]", norm)) >= 3 and n is None
        if state == "district":
            if not self._known_district(text) and (
                    len(norm.split()) > 3 or self._small_talk(norm) or norm in YES_WORDS or norm in NO_WORDS
                    or self.kb.decide(text)[0] != "none"):
                return None  # a question or a reply, not a place: answer it and keep waiting for the place
            u["district"] = self._district(text)
            u["state"] = ""
            return [self._menu(u)]
        if state == "cyc_date":
            d = parse_date(text, self.today())
            if d and d <= self.today():
                u["state"] = ""
                return self._log_period(u, d)
            return None if wordy else [Text(t("c_bad_date", L))]
        if state == "b_due":
            due = None
            if n is not None and 1 <= n <= 9:
                due = self.today() + timedelta(days=round((9 - n) * 30.4))
            elif n is None:
                due = parse_date(text, self.today())
            if due and 1 <= self._weeks_to(due) <= 42:
                return self._ask_goal(u, due)
            return None if wordy and not due else [Text(t("b_due_bad", L))]
        if state == "b_goal":
            if n is not None and 1 <= n <= len(opts):
                return None  # an option number
            if n is not None and 1000 <= n <= 200000:
                return self._make_plan(u, n)
            return None if wordy else [Text(t("b_amount_bad", L, min=fmt(1000), max=fmt(200000)))]
        if state.startswith("amt:"):
            purpose = state[4:]
            hi = 50000 if purpose == "save" else 500000
            if n is not None and 50 <= n <= hi:
                u["state"] = ""
                if purpose == "save":
                    return self._save(u, n)
                return self._spend(u, n, t("u_hospital", L) if purpose == "hospital" else t("u_other", L))
            return None if wordy else [Text(t("b_amount_bad", L, min=fmt(50), max=fmt(hi)))]
        if state == "qty":
            if n is not None and 1 <= n <= 20:
                return self._pay_step(u, n)
            return None if wordy else [Text(t("qty_bad", L))]
        if state == "bag":
            if n == 0:
                u["state"] = ""
                return self._bachat(u)
            if n is not None and 1 <= n <= 7:
                self.db.toggle_bag(u["uid"], n)
                return [Text(self._bag_text(u))]
            return None
        return None

    # choices
    def _choice(self, u: dict, cid: str) -> list:
        L, uid = u["lang"], u["uid"]
        if cid == "nav:back":
            return self._back(u)
        kind, _, arg = cid.partition(":")
        if kind == "c":
            return [self._menu(u)]
        if kind == "door":
            return self._door(u, arg)
        if kind == "crs" and arg in COURSES:
            return self._lesson(u, arg)
        if kind == "crsa" and arg in COURSES:
            return self._lesson(u, arg, restart=True)
        if kind == "mood":
            if arg == "start":
                return self._mood_start(u)
            if arg == "go":
                return self._mood_go(u)
            return [Text(t("mood_later_msg", L))]
        if kind == "mq":
            return self._mood_answer(u, arg)
        if kind == "goal":
            return self._goal(u, arg)
        if kind == "gw":
            return self._goal_weekly(u, arg)
        if kind == "m":
            return {"periods": lambda: self._topic(u, "periods"), "pregnancy": lambda: self._topic(u, "pregnancy"),
                    "after": lambda: self._topic(u, "after"), "cards": lambda: self._cards(u),
                    "bachat": lambda: self._bachat(u), "shop": lambda: self._shop(u),
                    "cycle": lambda: self._cycle_menu(u), "settings": lambda: self._settings(u),
                    "agent": lambda: self._agent_menu(u)}.get(arg, lambda: [self._menu(u)])()
        if kind == "tp":
            topic, _, page = arg.partition(":")
            if topic in ("periods", "pregnancy", "after") and page.isdigit():
                return self._topic(u, topic, int(page))
            return [self._menu(u)]
        if kind == "kb":
            if arg == "none":
                return self._unanswered(u, u["data"].pop("asked", ""), False)
            u["data"].pop("asked", None)
            e = self.kb.by_id.get(arg)
            return self._answer(u, e) if e and self.kb.usable(e) else [self._menu(u)]
        if kind == "card" and arg in CARD_KEYS:
            self.db.add_event(uid, u["district"], "card", arg, L)
            return [Image(f"cards/{arg}.png", t(f"card_{arg}", L)), Text(self.kb.danger_text(CARD_SIGN[arg], L))]
        if kind == "lang" and arg in LANGS:
            u["lang"], u["lang_locked"] = arg, 1
            return [Text(t("lang_set", arg)), self._menu(u)]
        if kind == "set":
            if arg == "lang":
                return [self._lang_menu(u)]
            if arg == "privacy":
                u["private"] = 0 if u["private"] else 1
                return [Text(t("privacy_on" if u["private"] else "privacy_off", L))]
            if arg == "delete":
                return [self._opt(u, t("delete_confirm", L), [("del:yes", t("delete_yes", L)), ("del:no", t("no", L))])]
        if kind == "del":
            if arg == "yes":
                self.db.delete_user(uid)
                u["_deleted"] = True
                return [Text(t("deleted", L))]
            return [Text(t("delete_cancel", L))]
        if kind == "cyc":
            if arg == "today":
                return self._log_period(u, self.today())
            if arg == "other":
                u["state"] = "cyc_date"
                return [Text(t("c_ask_date", L))]
            return self._next_period(u)
        if kind == "age":
            u["adult"] = 1 if arg == "yes" else 0
            return self._bachat(u)
        if kind == "link":
            return self._link(u)
        if kind == "g":
            return self._make_plan(u, int(arg))
        if kind == "plan":
            if arg == "now":
                return self._save(u, self._weekly(u))
            return [Text(t("b_later_msg", L))]
        if kind == "b":
            return self._bachat_action(u, arg)
        if kind == "use":
            if arg == "shop":
                return self._shop(u)
            u["state"] = "amt:hospital" if arg == "hospital" else "amt:other"
            return [Text(t("b_amount", L))]
        if kind == "born":
            if arg == "bill":
                u["state"] = "amt:hospital"
                return [Text(t("b_amount", L))]
            if arg == "care":
                e = self.kb.by_id.get("a_forty_days")
                return self._answer(u, e) if e and self.kb.usable(e) else self._topic(u, "after")
            return self._buffer_ask(u)
        if kind == "buf":
            n = int(arg)
            self.db.set_plan(uid, "buffer", goal=n * 26, weekly=n, base=self.wallet.balance(uid), start=self.today().isoformat())
            return [self._opt(u, self._money_text(u, t("buffer_ok", L) + "\n\n" + self._plan_card(u)),
                              [("plan:now", t("b_now", L)), ("plan:later", t("b_later", L))])]
        if kind == "s" and arg in self.products:
            u["data"]["prod"] = arg
            u["state"] = "qty"
            p = self.products[arg]
            return [Image(p["image"], f"{p['name']} · {fmt(p['price'])}\n{p['desc'].get(L, p['desc']['en'])}"),
                    self._opt(u, t("shop_qty", L, name=p["name"]), [("q:1", "1"), ("q:2", "2"), ("q:3", "3")])]
        if kind == "q":
            return self._pay_step(u, int(arg))
        if kind == "pay":
            return self._place_order(u, arg)
        if kind == "ag":
            return self._sale_confirm(u, arg == "yes")
        if kind == "a":
            if arg == "week":
                return [Text(self._week_summary(u))]
            if arg == "orders":
                return self._open_orders(u)
            if arg == "off":
                u["role"], u["agent_code"] = "woman", None
                u["data"].pop("agent_district", None)
                return [Text(t("a_off", L)), self._menu(u)]
        return [self._menu(u)]

    # building blocks
    def _opt(self, u: dict, body: str, options: list[tuple[str, str]], root: bool = False) -> Options:
        """Every list of choices after the main menu ends with Back, which returns to the list she saw before."""
        options = [tuple(o) for o in options if o[0] != "nav:back"]
        hist = u["data"].setdefault("hist", [])
        if root:
            hist[:] = [["menu"]]
        elif u.get("consent"):
            hist.append([body, [list(o) for o in options]])
            del hist[:-8]
            if len(options) < 10:  # WhatsApp lists hold 10 rows at most
                options.append(("nav:back", t("back", u["lang"])))
        u["data"]["opts"] = [list(o) for o in options]
        return Options(body, options, t("choose", u["lang"]))

    def _nav(self, u: dict) -> Options:
        """Back (and Menu) buttons under a reply that has no list of its own."""
        L = u["lang"]
        hist = u["data"].setdefault("hist", [])
        rows = [("nav:back", t("back", L))]
        if hist and hist[-1] != ["menu"]:
            rows.append(("m:menu", t("menu_btn", L)))
        hist.append(["nav"])
        del hist[:-8]
        u["data"]["opts"] = [list(r) for r in rows]
        return Options(t("nav_body", L), rows, t("choose", L))

    def _back(self, u: dict) -> list:
        u["state"] = ""
        u["data"].pop("mood", None)
        hist = u["data"].get("hist") or []
        if hist:
            hist.pop()  # the screen she is on now
        while hist and hist[-1] == ["nav"]:
            hist.pop()
        prev = hist.pop() if hist else ["menu"]
        if prev == ["menu"] or len(prev) != 2:
            return [self._menu(u)]
        body, rows = prev
        return [self._opt(u, body, [tuple(r) for r in rows])]

    def _menu(self, u: dict) -> Options:
        L = u["lang"]
        # Three doors (periods, after birth, money) plus pregnancy, cards, shop and settings. Health first, shop last but one.
        rows = [("door:periods", t("m_periods", L)), ("m:pregnancy", t("m_pregnancy", L)), ("door:after", t("m_after2", L)),
                ("m:cards", t("m_cards", L)), ("door:money", t("m_money", L)), ("m:shop", t("m_shop", L)),
                ("m:settings", t("m_settings", L))]
        if u["role"] == "agent":
            rows.append(("m:agent", t("m_agent", L)))
        body = t("menu", L)
        nudge = self._mood_nudge(u)
        if nudge:
            body += "\n\n" + nudge
        return self._opt(u, body, rows, root=True)

    def _door(self, u: dict, which: str) -> list:
        L = u["lang"]
        if which == "periods":
            rows = [("m:periods", t("d_questions", L))] + self._course_rows(("pehla", "maabeti"), L) + [("m:cycle", t("m_cycle", L))]
        elif which == "after":
            rows = [("m:after", t("d_questions", L))]
            if self._mood_ready():
                rows.append(("mood:start", t("d_mood", L)))
            rows += self._course_rows(("sukoon",), L)
        elif which == "money":
            rows = [("m:bachat", t("m_bachat", L))] + self._course_rows(("paisa",), L)
        else:
            return [self._menu(u)]
        return [self._opt(u, t(f"door_{which}", L), rows)]

    def _course_rows(self, names: tuple, L: str) -> list:
        return [(f"crs:{n}", t(COURSE_ROW[n], L)) for n in names if self.kb.course(n)]

    def _lang_menu(self, u: dict) -> Options:
        return self._opt(u, t("lang_pick", u["lang"]), [(f"lang:{c}", LANG_NAMES[c]) for c in LANGS])

    def _settings(self, u: dict) -> list:
        L = u["lang"]
        return [self._opt(u, t("settings", L), [("set:lang", t("s_lang", L)),
                                                ("set:privacy", t("s_show" if u["private"] else "s_hide", L)),
                                                ("set:delete", t("s_delete", L))])]

    def _known_district(self, text: str) -> str | None:
        n = re.sub(r"\d+", "", normalize(text)).strip()
        for k, v in DISTRICT_URDU.items():
            if normalize(k) in n:
                return v
        close = get_close_matches(n.title(), DISTRICTS, n=1, cutoff=0.8)
        if close:
            return close[0]
        padded = f" {n} "  # "Gulshan e Iqbal Karachi", "Hyderabad Latifabad": the district named inside
        return next((d for d in DISTRICTS if f" {normalize(d)} " in padded), None)

    def _district(self, text: str) -> str:
        known = self._known_district(text)
        if known:
            return known
        n = re.sub(r"\d+", "", normalize(text)).strip()
        return (n.title() if n.isascii() else n)[:40] or "Unknown"

    # health answers
    def _topic(self, u: dict, topic: str, page: int = 0) -> list:
        L = u["lang"]
        entries = self.kb.topic(topic)
        if not entries:
            return [Text(t("not_found", L))]
        per = 9 if len(entries) <= 9 else 8  # a WhatsApp list holds 10 rows: questions, More, Back
        page = max(0, min(page, (len(entries) - 1) // per))
        rows = [(f"kb:{e.id}", e.label(L)) for e in entries[page * per:(page + 1) * per]]
        if (page + 1) * per < len(entries):
            rows.append((f"tp:{topic}:{page + 1}", t("more_q", L)))
        return [self._opt(u, t("topic_pick", L), rows)]

    def _answer(self, u: dict, e: Entry) -> list:
        L = u["lang"]
        self.db.add_event(u["uid"], u["district"], "answer", e.id, L)
        out: list = [Text(e.answer(L) + "\n\n_" + t("menu_hint", L) + "_")]
        if e.card:
            out.append(Image(f"cards/{e.card}.png", t(f"card_{e.card}", L)))
        if e.id in ("a_mood", "a_ppd"):
            rows = ([("mood:start", t("d_mood", L))] if self._mood_ready() else []) + self._course_rows(("sukoon",), L)
            if rows:
                out.append(self._opt(u, t("choose", L), rows))
        return out

    # courses: short lessons in order, each reviewed like any answer
    def _courses(self, u: dict) -> list:
        L = u["lang"]
        rows = self._course_rows(COURSES, L)
        if not rows:
            return [Text(t("c_none", L))]
        return [self._opt(u, t("courses", L), rows)]

    def _lesson(self, u: dict, name: str, restart: bool = False) -> list:
        L = u["lang"]
        lessons = self.kb.course(name)
        if not lessons:
            return [Text(t("c_none", L))]
        done = u["data"].setdefault("crs", {})
        i = 0 if restart else int(done.get(name, 0))
        if i >= len(lessons):
            return [self._opt(u, t("c_done", L), [(f"crsa:{name}", t("c_again", L)), ("m:menu", t("c_menu", L))])]
        e = lessons[i]
        done[name] = i + 1
        self.db.add_event(u["uid"], u["district"], "lesson", e.id, L)
        body = e.answer(L) + "\n\n" + t("c_step", L, n=i + 1, total=len(lessons))
        if name == "maabeti":
            body += "\n" + (t("c_share_link", L, link=f"https://wa.me/{self.s.bot_number}?text=salam") if self.s.bot_number
                            else t("c_share", L))
        if i + 1 < len(lessons):
            return [self._opt(u, body, [(f"crs:{name}", t("c_next", L)), ("m:menu", t("c_menu", L))])]
        return [Text(body), self._opt(u, t("c_done", L), [(f"crsa:{name}", t("c_again", L)), ("m:menu", t("c_menu", L))])]

    # mood check: 3 questions, the score is never saved, only a low / support / urgent count without her code
    def _mood_ready(self) -> bool:
        return self.kb.all_usable(MOOD_IDS)

    def _mood_start(self, u: dict) -> list:
        L = u["lang"]
        if not self._mood_ready():
            return [Text(t("mood_none", L))]
        return [self._opt(u, t("mood_intro", L), [("mood:go", t("mood_go", L)), ("mood:later", t("mood_later", L))])]

    def _mood_go(self, u: dict) -> list:
        if not self._mood_ready():
            return [Text(t("mood_none", u["lang"]))]
        u["data"]["mood"] = {}
        return [self._mood_question(u, 1)]

    def _mood_question(self, u: dict, n: int) -> Options:
        L = u["lang"]
        body = self.kb.by_id[f"mood_q{n}"].answer(L)
        if n < 3:
            return self._opt(u, body, [(f"mq:{n}:{v}", t(f"ms_{v}", L)) for v in range(4)])
        return self._opt(u, body, [("mq:3:yes", t("yes", L)), ("mq:3:no", t("no", L))])

    def _mood_answer(self, u: dict, arg: str) -> list:
        L = u["lang"]
        m = re.fullmatch(r"([12]):([0-3])|3:(yes|no)", arg)
        if not m or not self._mood_ready():
            return self._mood_start(u)
        answers = u["data"].setdefault("mood", {})
        if m.group(1):
            answers[m.group(1)] = int(m.group(2))
            return [self._mood_question(u, int(m.group(1)) + 1)]
        harm = m.group(3) == "yes"
        score = int(answers.get("1", 0)) + int(answers.get("2", 0))
        u["data"].pop("mood", None)
        u["data"]["mood_last"] = self.today().isoformat()
        if harm:
            self.db.add_event("", u["district"], "mood", "urgent", L)
            return [Text(self.kb.danger_text("selfharm", L) + self._helpline(L))]
        if score >= MOOD_MID:
            self.db.add_event("", u["district"], "mood", "support", L)
            body = self.kb.by_id["mood_mid"].answer(L) + self._helpline(L)
            rows = self._course_rows(("sukoon",), L)
            return [self._opt(u, body, rows + [("m:menu", t("c_menu", L))])] if rows else [Text(body)]
        self.db.add_event("", u["district"], "mood", "low", L)
        return [Text(self.kb.by_id["mood_low"].answer(L))]

    def _mood_nudge(self, u: dict) -> str:
        """A gentle line in the menu, 10 days to a year after the birth, at most once a week and not within 4 weeks of a check."""
        if not u.get("born") or not self._mood_ready():
            return ""
        today = self.today()
        try:
            days = (today - date.fromisoformat(u["born"])).days
        except ValueError:
            return ""
        if not 10 <= days <= 365:
            return ""
        for key, gap in (("mood_last", 28), ("nudged", 7)):
            last = u["data"].get(key)
            if last and (today - date.fromisoformat(last)).days < gap:
                return ""
        u["data"]["nudged"] = today.isoformat()
        return t("mood_nudge", u["lang"])

    def _question(self, u: dict, text: str) -> list:
        L = u["lang"]
        status, entries, _score = self.kb.decide(text)
        mood_id = None
        if status == "sure" and entries[0].id in ("a_mood", "a_ppd"):
            mood_id = entries[0].id
        elif status != "sure" and danger.low_mood(text):
            # "bohat udaas rehti hoon", "I feel hopeless after my baby": the low mood answer, a helpline and the check
            mood_id = "a_ppd" if (danger.POST.search(normalize(text)) or danger.BABY.search(normalize(text))) else "a_mood"
        if mood_id and mood_id in self.kb.by_id and self.kb.usable(self.kb.by_id[mood_id]):
            out = self._answer(u, self.kb.by_id[mood_id])
            if self._helpline(L) and isinstance(out[0], Text):
                out[0] = Text(out[0].body + self._helpline(L))
            return out
        if mood_id:
            # The low mood answer is not approved yet (approved-only mode): still a kind fixed line and the helpline.
            self.db.add_event(u["uid"], u["district"], "lowmood", "", L)
            out = [Text(t("low_mood_safe", L) + self._helpline(L))]
            if self._mood_ready():
                out.append(self._opt(u, t("choose", L), [("mood:start", t("d_mood", L))]))
            return out
        if status == "sure":
            return self._answer(u, entries[0])
        if status == "ask" and entries:
            rows = [(f"kb:{e.id}", e.label(L)) for e in entries] + [("kb:none", t("none_of_these", L))]
            u["data"]["asked"] = self.kb.keywords_only(text)
            out = [self._opt(u, t("ask_which", L), rows)]
            if self.ai:
                out.insert(0, self._ai_answer(u, text, "ask"))
            if danger.worrying(text):
                out.insert(0, Text(t("safety_net", L)))
            return out
        worrying = danger.worrying(text)
        out = self._unanswered(u, self.kb.keywords_only(text), worrying)
        if self.ai:
            # A short AI reply to what she actually asked, then the menu to bring her back to Rehnuma's topics.
            out = [self._ai_answer(u, text, "none", fallback=[Text(t("not_found", L))])]
            if worrying:
                out.append(Text(t("safety_net", L)))
            out.append(self._menu(u))
        return out

    def _ai_answer(self, u: dict, text: str, mode: str, fallback: list | None = None) -> AIAnswer:
        L = u["lang"]
        passages = [(e.label(L), e.answer(L)) for e in self.kb.closest(text)]
        system, prompt = build_prompt(text, L, mode, passages)
        off = [Text(t("off_topic", L))] if mode == "none" else []
        return AIAnswer(prompt, fallback or [], t("ai_label", L), system, off)

    def _unanswered(self, u: dict, keywords: str, worrying: bool) -> list:
        # Only words the knowledge base already knows are kept: never her own sentence.
        self.db.add_unanswered(u["uid"], u["district"], u["lang"], keywords)
        self.db.add_event(u["uid"], u["district"], "unanswered", "", u["lang"])
        out = t("not_found", u["lang"])
        if worrying:
            out += "\n\n" + t("safety_net", u["lang"])
        return [Text(out)]

    def _helpline(self, L: str) -> str:
        return ("\n\n" + t("helpline", L, number=self.s.helpline)) if self.s.helpline else ""

    def _danger(self, sign: danger.Sign, L: str) -> list:
        extra = self._helpline(L) if sign.key == "selfharm" else ""
        body = self.kb.danger_text(sign.key, L)
        if sign.key == "violence" and self.s.violence_helpline and \
                not all(n in body for n in re.findall(r"\d{3,}", self.s.violence_helpline)):
            extra = "\n\n" + t("helpline", L, number=self.s.violence_helpline)  # only if the message lacks the numbers
        out: list = [Text(body + extra)]
        if sign.card:
            out.append(Image(f"cards/{sign.card}.png", t(f"card_{sign.card}", L)))
        return out

    def _cards(self, u: dict) -> list:
        L = u["lang"]
        return [Image("cards/all.png", t("m_cards", L)),
                self._opt(u, t("cards", L), [(f"card:{k}", t(f"card_{k}", L)) for k in CARD_KEYS])]

    # period log
    def _cycle_menu(self, u: dict) -> list:
        L = u["lang"]
        return [self._opt(u, t("cycle", L), [("cyc:today", t("c_today", L)), ("cyc:other", t("c_other", L)),
                                             ("cyc:next", t("c_when", L))])]

    def _log_period(self, u: dict, d: date) -> list:
        self.db.add_period(u["uid"], d)
        self.db.add_event(u["uid"], u["district"], "period_log", "", u["lang"])
        return [Text(t("c_logged", u["lang"], date=d.strftime("%d %b %Y")))]

    def _next_period(self, u: dict) -> list:
        L = u["lang"]
        dates = self.db.periods(u["uid"])
        if not dates:
            return [Text(t("c_need", L))]
        gaps = [(b - a).days for a, b in zip(dates, dates[1:]) if 15 <= (b - a).days <= 60][-6:]
        avg = round(sum(gaps) / len(gaps)) if gaps else 28
        nxt = dates[-1] + timedelta(days=avg)
        while nxt < self.today():
            nxt += timedelta(days=avg)
        lines = [t("c_next_msg", L, date=nxt.strftime("%d %b %Y"), days=avg)]
        if not gaps:
            lines.append(t("c_default", L))
        if avg < 21 or avg > 35:
            lines.append(t("c_irregular", L))
        return [Text("\n\n".join(lines))]

    # Bachat savings
    def _weeks_to(self, due: date) -> int:
        return math.ceil((due - self.today()).days / 7)

    def _preg_week(self, plan: dict) -> int:
        return min(42, max(1, 40 - self._weeks_to(date.fromisoformat(plan["due"])))) if plan and plan.get("due") else 0

    def _money(self, u: dict, n: int) -> str:
        return "PKR ••••" if u["private"] else fmt(n)

    def _money_text(self, u: dict, body: str) -> str:
        return (t("neutral", u["lang"]) + "\n\n" + body) if u["private"] else body

    def _demo(self, u: dict) -> str:
        return ("\n" + t("b_demo", u["lang"])) if getattr(self.wallet, "demo", False) else ""

    def _weekly(self, u: dict) -> int:
        plan = self.db.get_plan(u["uid"])
        if not plan:
            return 0
        if plan["kind"] in FIXED_GOALS:
            return plan["weekly"]
        left = plan["goal"] - self.wallet.balance(u["uid"])
        if left <= 0:
            return 0
        weeks = max(1, self._weeks_to(date.fromisoformat(plan["due"])))
        return max(100, math.ceil(left / weeks / 50) * 50)

    def _plan_card(self, u: dict) -> str:
        L, uid = u["lang"], u["uid"]
        plan = self.db.get_plan(uid)
        bal = self.wallet.balance(uid)
        got = max(0, bal - plan["base"]) if plan["kind"] in FIXED_GOALS else bal
        pct = min(100, round(got * 100 / plan["goal"])) if plan["goal"] else 0
        bar = "▓" * (pct // 10) + "░" * (10 - pct // 10)
        title = t(f"card_{plan['kind']}", L) if plan["kind"] in FIXED_GOALS else t("card_birth", L)
        lines = [f"*{title}*",
                 f"{self._money(u, got)} / {self._money(u, plan['goal'])} ({pct}%)", bar]
        wk = self._weekly(u)
        if wk and not u["born"]:
            lines.append(t("card_target", L, amt=self._money(u, wk)))
        if plan["kind"] == "birth" and not u["born"]:
            lines.append(t("card_weeks", L, week=self._preg_week(plan), left=max(0, self._weeks_to(date.fromisoformat(plan["due"])))))
        lines.append(t("card_total", L, amt=self._money(u, bal)))
        return "\n".join(lines)

    def _bachat(self, u: dict) -> list:
        L, uid = u["lang"], u["uid"]
        if u["adult"] == 0:
            return [Text(t("b_under18", L))]
        if u["adult"] is None:
            return [self._opt(u, t("b_intro", L) + "\n\n" + t("b_age", L), [("age:yes", t("yes", L)), ("age:no", t("no", L))])]
        if not self.wallet.is_linked(uid):
            return [self._opt(u, t("b_link", L), [("link:go", t("b_link_btn", L))])]
        if not self.db.get_plan(uid):
            u["state"] = "b_due"
            return [self._due_prompt(u)]
        return self._bachat_menu(u)

    def _due_prompt(self, u: dict) -> Options:
        """Asks for the due date; she can also pick a goal that is not the birth. Typed dates and months still work."""
        return self._opt(u, t("b_due", u["lang"]), [("goal:pick", t("goal_other", u["lang"]))])

    def _goal(self, u: dict, arg: str) -> list:
        L, uid = u["lang"], u["uid"]
        if not u["adult"] or not self.wallet.is_linked(uid):
            return self._bachat(u)
        if arg == "birth":
            u["state"] = "b_due"
            return [Text(t("b_due", L))]
        if arg in FIXED_GOALS:
            u["state"] = ""
            return [self._opt(u, t("goal_weekly", L, name=t(f"g_{arg}", L)), [(f"gw:{arg}:{n}", fmt(n)) for n in (100, 200, 300)])]
        u["state"] = ""
        return [self._opt(u, t("goal_pick", L), [("goal:birth", t("g_birth", L))] + [(f"goal:{k}", t(f"g_{k}", L)) for k in
                                                                                   ("school", "pads", "buffer")])]

    def _goal_weekly(self, u: dict, arg: str) -> list:
        L, uid = u["lang"], u["uid"]
        m = re.fullmatch(r"(buffer|school|pads):(100|200|300)", arg)
        if not m or not u["adult"] or not self.wallet.is_linked(uid):
            return self._bachat(u)
        kind, n = m.group(1), int(m.group(2))
        self.db.set_plan(uid, kind, goal=n * 26, weekly=n, base=self.wallet.balance(uid), start=self.today().isoformat())
        self.db.add_event(uid, u["district"], "bachat", f"goal_{kind}", L)
        body = t("goal_ok", L, name=t(f"g_{kind}", L)) + "\n\n" + self._plan_card(u)
        return [self._opt(u, self._money_text(u, body), [("plan:now", t("b_now", L)), ("plan:later", t("b_later", L))])]

    def _link(self, u: dict) -> list:
        L = u["lang"]
        r = self.wallet.link(u["uid"])
        if r.status == "pending":
            return [Text(t("b_pending", L))]
        if r.status != "approved":
            return [Text(t("b_failed", L))]
        u["state"] = "b_due"
        return [Text(t("b_linked", L) + self._demo(u)), self._due_prompt(u)]

    def _ask_goal(self, u: dict, due: date) -> list:
        L = u["lang"]
        u["data"]["due"] = due.isoformat()
        u["state"] = "b_goal"
        district = (self.costs.get("districts") or {}).get(u["district"] or "", {})
        suggest = district.get("goal", self.costs.get("default_goal", 8000))
        choices = district.get("choices") or self.costs.get("goal_choices", [6000, 8000, 12000])
        return [self._opt(u, t("b_goal", L, weeks=self._weeks_to(due), suggest=fmt(suggest)),
                          [(f"g:{g}", fmt(g)) for g in choices[:3]])]

    def _make_plan(self, u: dict, goal: int) -> list:
        L = u["lang"]
        due = u["data"].pop("due", None)
        plan = self.db.get_plan(u["uid"])
        if not due and plan and plan.get("due"):
            due = plan["due"]
        if not due:
            u["state"] = "b_due"
            return [Text(t("b_due", L))]
        self.db.set_plan(u["uid"], "birth", goal=goal, due=due, start=self.today().isoformat())
        u["state"] = ""
        self.db.add_event(u["uid"], u["district"], "bachat", "plan", L)
        body = t("b_plan", L) + "\n\n" + self._plan_card(u) + "\n\n" + t("b_plan_tip", L)
        return [self._opt(u, self._money_text(u, body), [("plan:now", t("b_now", L)), ("plan:later", t("b_later", L))])]

    def _bachat_menu(self, u: dict) -> list:
        L, uid = u["lang"], u["uid"]
        plan = self.db.get_plan(uid)
        rows = []
        if self._weekly(u) > 0 and not (u["born"] and plan["kind"] == "birth"):
            rows.append(("b:save", t("bm_save", L)))
        rows += [("b:other", t("bm_other", L)), ("b:family", t("bm_family", L)), ("b:use", t("bm_use", L)),
                 ("b:history", t("bm_history", L))]
        week = self._preg_week(plan) if plan["kind"] == "birth" else 0
        if plan["kind"] == "birth" and not u["born"]:
            if week >= 30:
                rows.append(("b:bag", t("bm_bag", L)))
            if week >= 34:
                rows.append(("b:born", t("bm_born", L)))
        if u["born"] and plan["kind"] == "birth":
            rows.append(("b:buffer", t("bm_buffer", L)))
        rows += [("b:goal", t("bm_goal", L)), ("b:change", t("bm_change", L))]
        return [self._opt(u, self._money_text(u, t("b_menu", L) + "\n\n" + self._plan_card(u)), rows)]

    def _bachat_action(self, u: dict, arg: str) -> list:
        L, uid = u["lang"], u["uid"]
        if not self.db.get_plan(uid) and arg not in ("change",):
            return self._bachat(u)
        if arg == "save":
            return self._save(u, self._weekly(u))
        if arg == "other":
            u["state"] = "amt:save"
            return [Text(t("b_amount", L))]
        if arg == "family":
            code = self.db.topup_code(uid, lambda: f"RB{self.rng.randint(100000, 999999)}")
            return [Text(t("b_family", L, code=code) + self._demo(u))]
        if arg == "use":
            bal = self.wallet.balance(uid)
            if bal <= 0:
                return [Text(t("b_empty", L))]
            return [self._opt(u, self._money_text(u, t("b_use", L, amt=self._money(u, bal))),
                              [("use:hospital", t("u_hospital", L)), ("use:shop", t("u_shop", L)), ("use:other", t("u_other", L))])]
        if arg == "history":
            rows = self.wallet.history(uid, 8)
            if not rows:
                return [Text(t("b_history_empty", L))]
            lines = [f"{r['ts'][:10]} · {t('h_' + r['kind'], L)} · {'−' if r['kind'] == 'spend' else '+'} {self._money(u, r['amount'])}"
                     for r in rows]
            return [Text(self._money_text(u, t("b_history", L) + "\n" + "\n".join(lines)))]
        plan = self.db.get_plan(uid)
        if arg in ("bag", "born") and (u["born"] or not plan or plan["kind"] != "birth"):
            return self._bachat_menu(u)  # a button from an old message: the baby is born or the plan has changed
        if arg == "bag":
            u["state"] = "bag"
            return [Text(self._bag_text(u))]
        if arg == "born":
            u["born"] = self.today().isoformat()
            self.db.add_event(uid, u["district"], "bachat", "born", L)
            return [self._opt(u, self._money_text(u, t("born", L) + "\n\n" + self._plan_card(u)),
                              [("born:bill", t("born_bill", L)), ("born:care", t("born_care", L)), ("born:buffer", t("bm_buffer", L))])]
        if arg == "buffer":
            return self._buffer_ask(u)
        if arg == "goal":
            return self._goal(u, "pick")
        if arg == "change":
            u["state"] = "b_due"
            return [Text(t("b_due", L))]
        return self._bachat_menu(u)

    def _buffer_ask(self, u: dict) -> list:
        return [self._opt(u, t("buffer_ask", u["lang"]), [(f"buf:{n}", fmt(n)) for n in (100, 200, 300)])]

    def _bag_text(self, u: dict) -> str:
        L = u["lang"]
        ticked = self.db.bag(u["uid"])
        items = t("bag_items", L).split("|")
        lines = [f"{i}. {'✅' if i in ticked else '⬜'} {name}" for i, name in enumerate(items, 1)]
        return t("bag", L) + "\n\n" + "\n".join(lines)

    def _save(self, u: dict, amount: int) -> list:
        L, uid = u["lang"], u["uid"]
        if amount <= 0:
            return [Text(t("b_goal_done", L))]
        r = self.wallet.save(uid, amount, "bachat")
        if r.status == "pending":
            return [Text(t("b_pending", L))]
        if r.status != "approved":
            return [Text(t("b_failed", L))]
        self.db.add_event(uid, u["district"], "bachat", "save", L)
        plan = self.db.get_plan(uid)
        body = t("b_saved", L, amt=self._money(u, amount)) + self._demo(u)
        if plan:
            body += "\n\n" + self._plan_card(u)
            if plan["kind"] == "birth" and self.wallet.balance(uid) >= plan["goal"]:
                body += "\n\n" + t("b_goal_done", L)
        return [Text(self._money_text(u, body))]

    def _spend(self, u: dict, amount: int, note: str) -> list:
        L, uid = u["lang"], u["uid"]
        bal = self.wallet.balance(uid)
        if amount > bal:
            return [Text(self._money_text(u, t("b_not_enough", L, amt=self._money(u, bal))))]
        r = self.wallet.spend(uid, amount, note)
        if r.status == "pending":
            return [Text(t("b_pending", L))]
        if r.status != "approved":
            return [Text(t("b_failed", L))]
        body = t("b_spent", L, amt=self._money(u, amount)) + self._demo(u)
        if self.db.get_plan(uid):
            body += "\n\n" + self._plan_card(u)
        return [Text(self._money_text(u, body))]

    def _topup(self, sender: str, lang: str, code: str, amount: int) -> list:
        if self.db.failed_attempts(sender, "topup") >= MAX_WRONG_CODES:
            return [Text(t("too_many_tries", lang))]
        owner = self.db.topup_owner(code)
        if not owner:
            self.db.add_failed_attempt(sender, "topup")
            return [Text(t("topup_bad", lang))]
        if not 50 <= amount <= 100000:
            return [Text(t("topup_bad", lang))]
        r = self.wallet.topup(owner, amount, "family")
        if r.status != "approved":
            return [Text(t("b_pending" if r.status == "pending" else "b_failed", lang))]
        demo = ("\n" + t("b_demo", lang)) if getattr(self.wallet, "demo", False) else ""
        return [Text(t("topup_ok", lang, amt=fmt(amount)) + demo)]

    # Kamfit and Neatex orders
    def _shop(self, u: dict) -> list:
        L = u["lang"]
        plan = self.db.get_plan(u["uid"])
        keys = list(self.products)
        if (plan and plan["kind"] == "birth") or u["born"]:
            keys.sort(key=lambda k: k != "neatex")
        lines = [f"• *{self.products[k]['name']}*: {fmt(self.products[k]['price'])}" for k in keys]
        body = t("shop", L) + "\n\n" + "\n".join(lines) + "\n" + t("demo_prices", L)
        return [self._opt(u, body, [(f"s:{k}", f"{self.products[k]['short']} · {fmt(self.products[k]['price'])}") for k in keys])]

    def _pay_step(self, u: dict, qty: int) -> list:
        L, uid = u["lang"], u["uid"]
        key = u["data"].get("prod")
        if key not in self.products:
            return self._shop(u)
        p = self.products[key]
        total = p["price"] * qty
        u["data"]["qty"] = qty
        u["state"] = ""
        rows = [("pay:cash", t("pay_cash", L))]
        if u["adult"] and self.wallet.is_linked(uid) and self.wallet.balance(uid) >= total:
            rows.append(("pay:wallet", t("pay_wallet", L)))
        return [self._opt(u, t("shop_pay", L, name=p["name"], qty=qty, total=fmt(total)), rows)]

    def _place_order(self, u: dict, how: str) -> list:
        L, uid = u["lang"], u["uid"]
        key, qty = u["data"].get("prod"), int(u["data"].get("qty") or 0)
        if key not in self.products or qty < 1:
            return self._shop(u)
        p = self.products[key]
        total = p["price"] * qty
        if how == "wallet":
            r = self.wallet.spend(uid, total, p["name"])
            if r.status == "pending":
                return [Text(t("b_pending", L))]
            if r.status != "approved":
                return [Text(t("b_failed", L))]
        code = self.db.new_order(lambda: f"R{self.rng.randint(100000, 999999)}", uid, u["district"], key, qty, total, how)
        self.db.add_event(uid, u["district"], "order", key, L)
        u["data"].pop("prod", None)
        u["data"].pop("qty", None)
        pay = t("pay_cash" if how == "cash" else "pay_wallet", L)
        return [Text(t("shop_done", L, code=code, name=p["name"], qty=qty, total=fmt(total), pay=pay)
                     + (self._demo(u) if how == "wallet" else ""))]

    # Agent Hisaab
    def _agent_on(self, u: dict, code: str) -> list:
        L = u["lang"]
        if self.db.failed_attempts(u["uid"], "agent") >= MAX_WRONG_CODES:
            return [Text(t("too_many_tries", L))]
        district = self.s.agent_codes.get(code)
        if not district:
            self.db.add_failed_attempt(u["uid"], "agent")
            return [Text(t("a_bad_code", L))]
        u["role"], u["agent_code"] = "agent", code
        u["data"]["agent_district"] = district
        u["state"] = ""
        return self._agent_menu(u)

    def _agent_menu(self, u: dict) -> list:
        L = u["lang"]
        if u["role"] != "agent":
            return [Text(t("a_info", L))]
        return [self._opt(u, t("a_on", L, district=u["data"].get("agent_district", "")),
                          [("a:week", t("a_week_btn", L)), ("a:orders", t("a_orders_btn", L)), ("a:off", t("a_off_btn", L))])]

    def _sales_note(self, u: dict, text: str, voice: bool) -> list:
        L = u["lang"]
        items, pay = parse_sales(text)
        heard = (t("voice_heard", L, text=text) + "\n\n") if voice else ""
        if not items:
            e, _ = self.kb.match(text)
            if e:
                return self._answer(u, e)
            return [Text(heard + t("a_none", L))]
        u["data"]["pending_sale"] = {"items": items, "pay": pay}
        total = sum(self.products[p.lower()]["price"] * n for p, n in items if p.lower() in self.products)
        lines = "\n".join(f"• {p}: {n} packet" for p, n in items)
        lines += f"\n• Payment: {t('pay_l_' + pay, L)}\n• {fmt(total)}"
        return [self._opt(u, heard + t("a_confirm", L, lines=lines), [("ag:yes", t("yes", L)), ("ag:no", t("a_wrong", L))])]

    def _sale_confirm(self, u: dict, ok: bool) -> list:
        L = u["lang"]
        pending = u["data"].pop("pending_sale", None)
        if not ok or not pending or u["role"] != "agent":
            return [Text(t("a_retry", L))]
        self.db.add_sales(u["agent_code"], u["data"].get("agent_district"), [tuple(x) for x in pending["items"]], pending["pay"])
        return [Text(t("a_saved", L) + "\n\n" + self._week_summary(u))]

    def _week_summary(self, u: dict) -> str:
        since = datetime.now(timezone.utc) - timedelta(days=7)
        s = self.db.sales_since(u["agent_code"] or "", since)
        k, n = s.get("Kamfit", 0), s.get("Neatex", 0)
        total = k * self.products["kamfit"]["price"] + n * self.products["neatex"]["price"]
        return t("a_week", u["lang"], k=k, n=n, total=fmt(total))

    def _open_orders(self, u: dict) -> list:
        L, district = u["lang"], u["data"].get("agent_district", "")
        if u["role"] != "agent":
            return [Text(t("a_info", L))]
        orders = self.db.open_orders(district)
        if not orders:
            return [Text(t("a_orders_none", L, district=district))]
        lines = "\n".join(f"• {o['code']} · {self.products.get(o['product'], {}).get('short', o['product'])} × {o['qty']} · "
                          f"{fmt(o['total'])} · {t('pay_l_' + ('wallet' if o['pay'] == 'wallet' else 'cash'), L)}"
                          for o in orders[:15])
        return [Text(t("a_orders", L, district=district, lines=lines, code=orders[0]["code"]))]

    def _order_done(self, u: dict, code: str) -> list:
        L = u["lang"]
        ok = self.db.close_order(code, u["data"].get("agent_district", ""), u["agent_code"] or "")
        return [Text(t("a_done" if ok else "a_done_bad", L, code=code))]
