import json
import random
import shutil
from datetime import date
from pathlib import Path

import pytest

from rehnuma.config import ROOT_DIR, Settings
from rehnuma.db import DB
from rehnuma.engine import Engine
from rehnuma.kb import KB
from rehnuma.replies import Image, Inbound, Options, Text
from rehnuma.wallet import DemoWallet

TODAY = date(2026, 11, 29)
PHONE = "923001234567"


@pytest.fixture
def settings():
    return Settings.from_env({"REHNUMA_DEV": "1", "REHNUMA_AGENT_CODES": "4821:Karachi,5532:Hyderabad"})


@pytest.fixture
def kb():
    return KB.load(str(ROOT_DIR / "kb" / "knowledge_base.json"))


@pytest.fixture
def kb_copy(tmp_path):
    """A copy of the knowledge base with every review cleared, for testing the review mechanics from scratch."""
    p = tmp_path / "knowledge_base.json"
    raw = json.loads((ROOT_DIR / "kb" / "knowledge_base.json").read_text(encoding="utf-8"))
    for item in raw["entries"]:
        item["review"] = {"status": "Pending", "comment": "", "reviewed_hash": ""}
    p.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def engine(settings, kb):
    db = DB(":memory:")
    return Engine(settings, db, kb, DemoWallet(db), today=lambda: TODAY, rng=random.Random(7))


def text_of(replies) -> str:
    parts = []
    for r in replies:
        if isinstance(r, Text):
            parts.append(r.body)
        elif isinstance(r, Options):
            parts.append(r.body + "\n" + "\n".join(t for _, t in r.options))
        elif isinstance(r, Image):
            parts.append(f"[image {r.path}] {r.caption}")
    return "\n".join(parts)


class Chat:
    def __init__(self, engine, phone=PHONE):
        self.e, self.phone, self.last = engine, phone, []

    def say(self, text):
        self.last = self.e.handle(self.phone, Inbound(text=text))
        return text_of(self.last)

    def tap(self, choice):
        self.last = self.e.handle(self.phone, Inbound(choice=choice, kind="choice"))
        return text_of(self.last)

    def options(self, nav=False):
        """Options in the last reply; nav=False leaves out the Back / Menu buttons every screen now carries."""
        opts = [o for r in self.last if isinstance(r, Options) for o in r.options]
        if nav:
            return opts
        navs = [r for r in self.last if isinstance(r, Options) and r.options and r.options[0][0] == "nav:back"]
        skip = {o for r in navs for o in r.options}
        return [o for o in opts if o[0] != "nav:back" and o not in skip]

    def join(self, district="Karachi"):
        self.say("salam")
        self.say("1")
        return self.say(district)


@pytest.fixture
def chat(engine):
    return Chat(engine)
