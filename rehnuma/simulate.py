"""Try Rehnuma on your own computer, no WhatsApp needed.

    python3 -m rehnuma.simulate --demo    # watch a sample conversation
    python3 -m rehnuma.simulate           # chat yourself (type QUIT to stop)
"""
from __future__ import annotations

import argparse
import sys
import textwrap

from .config import Settings
from .db import DB
from .engine import Engine
from .kb import KB
from .replies import Image, Inbound, Options, Text
from .wallet import DemoWallet

DEMO = [
    "salam", "1", "Karachi",
    "period mein dard",
    "پیریڈ میں نہانا چاہیے؟",
    "pregnant hoon aur khoon aa raha hai",
    "PERIOD 01-11-2026", "PERIOD", "NEXT",
    "BACHAT", "haan", "1", "6", "2", "1",
    "BACHAT", "3",
    "TOPUP {code} 1000",
    "MENU", "6", "2", "2", "2",
    "MENU", "3", "2", "1", "3", "2", "nahi",
    "SABAQ", "1", "1",
    "AGENT 4821", "Aaj Kamfit ke 12 packet aur Neatex ke 5 packet bechey, sab cash mein", "1", "ORDERS",
    "DELETE", "1",
]


def render(reply) -> str:
    if isinstance(reply, Text):
        return reply.body
    if isinstance(reply, Image):
        return f"[picture: {reply.path}] {reply.caption}"
    if isinstance(reply, Options):
        rows = "\n".join(f"  {i}. {title}" for i, (_, title) in enumerate(reply.options, 1))
        return f"{reply.body}\n{rows}"
    return str(reply)


def show(replies) -> None:
    for r in replies:
        print(textwrap.indent(render(r), "    "))
        print()


def make_engine(db_path: str = ":memory:") -> Engine:
    s = Settings.from_env({"REHNUMA_DEV": "1", "REHNUMA_AGENT_CODES": "4821:Karachi", "REHNUMA_RATE_PER_MINUTE": "1000"})
    s.db_path = db_path
    db = DB(db_path)
    return Engine(s, db, KB.load(s.kb_path, s.approved_only), DemoWallet(db))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Chat with Rehnuma in the terminal")
    ap.add_argument("--demo", action="store_true", help="play a sample conversation")
    ap.add_argument("--phone", default="923001234567")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    eng = make_engine()
    if args.demo:
        family = "923009999999"
        for line in DEMO:
            if line.startswith("TOPUP"):
                code = eng.db.topup_code(eng.uid(args.phone), lambda: "RB0000")
                line = line.format(code=code)
                print(f"Family ({family[-4:]}): {line}")
                show(eng.handle(family, Inbound(text=line)))
                continue
            print(f"Her: {line}")
            show(eng.handle(args.phone, Inbound(text=line)))
        return
    print("Rehnuma simulator. Type a message; QUIT to stop.\n")
    while True:
        try:
            line = input("You: ").strip()
        except EOFError:
            break
        if line.upper() == "QUIT":
            break
        show(eng.handle(args.phone, Inbound(text=line)))


if __name__ == "__main__":
    main()
