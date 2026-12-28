"""Read the doctor's decisions back into the knowledge base.

    python3 tools/import_review.py Rehnuma_KB_Medical_Review_Batch2.xlsx [kb/knowledge_base.json]

An approval only counts for the exact wording the doctor saw (checked with the content hash). If an answer was
edited after the sheet was made, that row is skipped and must be reviewed again.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openpyxl import load_workbook  # noqa: E402

from rehnuma.kb import KB  # noqa: E402


def import_review(xlsx: str, kb_path: str = "kb/knowledge_base.json") -> dict:
    kb = KB.load(kb_path)
    ws = load_workbook(xlsx, data_only=True)["Review"]
    head = [str(c.value or "").strip() for c in ws[1]]
    col = {name: head.index(name) for name in ("ID", "Content hash", "Decision", "Doctor comment")}
    result = {"approved": [], "needs_change": [], "stale": [], "unknown": []}
    for row in ws.iter_rows(min_row=2, values_only=True):
        eid = str(row[col["ID"]] or "").strip()
        if not eid:
            continue
        e = kb.by_id.get(eid)
        if not e:
            result["unknown"].append(eid)
            continue
        decision = str(row[col["Decision"]] or "").strip().lower()
        comment = str(row[col["Doctor comment"]] or "").strip()
        if not decision:
            continue
        if str(row[col["Content hash"]] or "").strip() != e.content_hash():
            result["stale"].append(eid)
            continue
        if decision.startswith("approved"):
            e.review = {"status": "Approved", "comment": comment, "reviewed_hash": e.content_hash()}
            result["approved"].append(eid)
        elif decision.startswith("needs"):
            e.review = {"status": "Needs change", "comment": comment, "reviewed_hash": ""}
            result["needs_change"].append((eid, comment))
    kb.save(kb_path)
    result["counts"] = KB.load(kb_path).counts()
    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    r = import_review(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "kb/knowledge_base.json")
    c = r["counts"]
    print(f"Approved now: {c['approved']} of {c['entries']} (danger messages: {c['urgent_approved']} of {c['urgent']})")
    if r["needs_change"]:
        print("\nNeeds change (fix in kb/knowledge_base.json in every language, then export again):")
        for eid, comment in r["needs_change"]:
            print(f"  {eid}: {comment or '(no comment)'}")
    if r["stale"]:
        print("\nSkipped because the answer changed after the sheet was made (review again):", ", ".join(r["stale"]))
    if r["unknown"]:
        print("\nIDs not in the knowledge base:", ", ".join(r["unknown"]))
    if c["urgent_approved"] < c["urgent"]:
        print("\nNot ready for the pilot: some danger messages (red rows) are not approved.")
