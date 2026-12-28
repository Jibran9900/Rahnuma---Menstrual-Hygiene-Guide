"""Measure the danger check on phrases written by Lady Health Workers, clinicians or pilot users.

    python3 tools/danger_eval.py phrases.csv            # rules only
    python3 tools/danger_eval.py phrases.csv --template  # write an empty sheet to hand out

The CSV has two columns: text, expected. "expected" is a danger sign key (see SIGNS below) or NONE for an everyday
message. Ask 2 or 3 LHWs to write at least 100 real ways women describe each sign, in the words women use, plus as
many everyday questions. Keep this set separate from tests/data/danger_phrases.json until it has been measured once,
so the first number is honest; then add the misses to the rules and to the test set.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rehnuma.danger import SIGN_KEYS, SIGN_MEANING, detect  # noqa: E402

SIGNS = SIGN_KEYS


def evaluate(rows: list[tuple[str, str]]) -> dict:
    """rows: (text, expected). Returns caught / missed / false alarms, overall and per sign."""
    per = {k: Counter() for k in SIGN_KEYS}
    missed, false, wrong_sign = [], [], []
    calm = calm_ok = 0
    for text, expected in rows:
        expected = (expected or "NONE").strip()
        s = detect(text)
        if expected.upper() == "NONE":
            calm += 1
            if s:
                false.append((text, s.key))
            else:
                calm_ok += 1
            continue
        per.setdefault(expected, Counter())["n"] += 1
        if s:
            per[expected]["alarm"] += 1
            if s.key != expected:
                wrong_sign.append((text, expected, s.key))
        else:
            missed.append((text, expected))
    danger_n = sum(c["n"] for c in per.values())
    raised = sum(c["alarm"] for c in per.values())
    return {"danger": danger_n, "raised": raised, "calm": calm, "false_alarms": len(false),
            "recall": raised / danger_n if danger_n else None, "missed": missed, "false": false,
            "other_sign": wrong_sign, "per_sign": {k: dict(c) for k, c in per.items() if c}}


def template(path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "expected", "what the sign means (for the writer)"])
        for k in SIGN_KEYS:
            w.writerow(["", k, SIGN_MEANING.get(k, "")])
        w.writerow(["", "NONE", "an everyday message that is NOT a danger sign"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--template", action="store_true")
    a = ap.parse_args()
    if a.template:
        template(a.csv)
        print(f"Wrote {a.csv}")
        sys.exit(0)
    with open(a.csv, encoding="utf-8") as f:
        rows = [(r["text"], r["expected"]) for r in csv.DictReader(f) if (r.get("text") or "").strip()]
    r = evaluate(rows)
    print(f"Danger messages: {r['raised']} of {r['danger']} raised an alarm"
          + (f" ({r['recall']:.0%})" if r["recall"] is not None else ""))
    print(f"Everyday messages: {r['false_alarms']} false alarms out of {r['calm']}")
    for k, c in r["per_sign"].items():
        print(f"  {k:12} {c.get('alarm', 0)}/{c.get('n', 0)}")
    for t, e in r["missed"]:
        print(f"MISSED [{e}] {t}")
    for t, k in r["false"]:
        print(f"FALSE ALARM [{k}] {t}")
