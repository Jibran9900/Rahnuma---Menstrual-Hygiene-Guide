"""Pilot report for partners and funders, from anonymised data only.

    python3 tools/needs_map.py /data/rehnuma.db /data/reports

If the database is encrypted, run it with the same REHNUMA_DB_KEY the server uses (it is read from the environment).

Writes pilot_summary.md and needs_by_district.csv. Districts with fewer than 5 women are merged into "Other"
so nobody can be identified.
"""
from __future__ import annotations

import csv
import os
import sys
from collections import Counter
from pathlib import Path

MIN_GROUP = 5


def build(db_path: str, out_dir: str, key: str | None = None) -> dict:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from rehnuma.db import DB  # opens encrypted databases too
    con = DB(db_path, os.environ.get("REHNUMA_DB_KEY", "") if key is None else key).con
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    users = [dict(r) for r in con.execute("SELECT uid, district, lang FROM users WHERE consent=1 AND role!='agent'")]
    size = Counter(u["district"] or "Unknown" for u in users)
    area = {u["uid"]: (u["district"] or "Unknown") if size[u["district"] or "Unknown"] >= MIN_GROUP else "Other" for u in users}
    events = [dict(r) for r in con.execute("SELECT uid, kind, topic FROM events")]
    rows: dict[str, dict] = {}
    for u in users:
        r = rows.setdefault(area[u["uid"]], {"district": area[u["uid"]], "women": 0, "answers": 0, "danger_signs": 0,
                                             "unanswered": 0, "savings_plans": 0, "orders": 0, "topics": Counter()})
        r["women"] += 1
    for e in events:
        if e["uid"] not in area:
            continue
        r = rows[area[e["uid"]]]
        if e["kind"] == "answer":
            r["answers"] += 1
            r["topics"][e["topic"]] += 1
        elif e["kind"] == "danger":
            r["danger_signs"] += 1
        elif e["kind"] == "unanswered":
            r["unanswered"] += 1
        elif e["kind"] == "bachat" and e["topic"] == "plan":
            r["savings_plans"] += 1
        elif e["kind"] == "order":
            r["orders"] += 1
    with open(out / "needs_by_district.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["district", "women", "answers", "top_topic", "danger_signs", "unanswered", "savings_plans", "orders"])
        for r in sorted(rows.values(), key=lambda r: (r["district"] == "Other", -r["women"])):
            top = r["topics"].most_common(1)[0][0] if r["topics"] else ""
            w.writerow([r["district"], r["women"], r["answers"], top, r["danger_signs"], r["unanswered"],
                        r["savings_plans"], r["orders"]])
    topics = Counter(e["topic"] for e in events if e["kind"] == "answer")
    mood = Counter(e["topic"] for e in events if e["kind"] == "mood")
    langs = Counter(u["lang"] for u in users)
    unanswered = Counter(r["text"].strip().lower() for r in con.execute("SELECT text FROM unanswered"))
    agents = con.execute("SELECT COUNT(DISTINCT agent) AS n, COALESCE(SUM(packs),0) AS p FROM sales").fetchone()
    lines = ["# Rehnuma pilot summary", "",
             f"- Women who joined: {len(users)}",
             f"- Questions answered: {sum(topics.values())}",
             f"- Danger signs flagged (sent to hospital): {sum(1 for e in events if e['kind'] == 'danger')}",
             f"- Savings plans started: {sum(1 for e in events if e['kind'] == 'bachat' and e['topic'] == 'plan')}",
             f"- Orders placed in chat: {sum(1 for e in events if e['kind'] == 'order')}",
             f"- Agents using Hisaab: {agents['n']}, packs logged: {agents['p']}",
             f"- Lessons read: {sum(1 for e in events if e['kind'] == 'lesson')}, by course: " +
             (", ".join(f"{k} {v}" for k, v in sorted(Counter(e['topic'].split('_')[1] for e in events
                                                         if e['kind'] == 'lesson' and '_' in e['topic']).items())) or "none"),
             f"- Mood checks: {sum(1 for e in events if e['kind'] == 'mood')} (doing OK {mood['low']}, "
             f"support suggested {mood['support']}, urgent {mood['urgent']}). Scores are never stored.",
             f"- Other savings goals started: " +
             (", ".join(f"{k[5:]} {v}" for k, v in sorted(Counter(e['topic'] for e in events if e['kind'] == 'bachat'
                                                                  and e['topic'].startswith('goal_')).items())) or "none"),
             f"- Languages: " + ", ".join(f"{k} {v}" for k, v in langs.most_common()), "",
             "## Most asked topics", ""] + [f"- {k}: {v}" for k, v in topics.most_common(10)] + \
            ["", "## Questions Rehnuma could not answer yet", "",
             "Only the words the knowledge base already knows are kept, never her own sentence. "
             "Add common topics to the knowledge base (with doctor review).", ""] + \
            [f"- ({n}) {q}" for q, n in unanswered.most_common(20)] + \
            ["", f"Districts with fewer than {MIN_GROUP} women are grouped as Other."]
    (out / "pilot_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"women": len(users), "districts": sorted(rows)}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    r = build(sys.argv[1], sys.argv[2])
    print(f"Report written to {sys.argv[2]}: {r['women']} women, areas: {', '.join(r['districts']) or 'none'}")
