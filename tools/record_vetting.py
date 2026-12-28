"""Record a doctor's sign-off, with a record that can be checked later.

    python3 tools/record_vetting.py --doctor "Dr Ayesha Khan" --reg 12345-S --date 2026-12-06 ID [ID ...]
    python3 tools/record_vetting.py --doctor "..." --reg ... --date ... --from-file ids.txt
    python3 tools/record_vetting.py --check            # list approved answers that have no signed record

Each entry is marked Approved for its CURRENT wording only (the content hash), exactly as import_review.py does.
Edit an answer afterwards and it drops back to unapproved until it is vetted again.

For every run a record is written to kb/vetting_records/<date>_<reg>.json with, per answer: the decision, the
content hash and the exact wording approved in all four languages, plus the doctor's name, PMDC registration number
and date, and a SHA-256 of the whole record. A printable sign-off sheet (.txt) is written beside it: print it, have
the doctor sign and date it, scan it and keep the scan with the record (its file name goes in "signed_scan").
Prefer the review sheet (export_review_sheet.py / import_review.py) for the review itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rehnuma.kb import KB  # noqa: E402

# PMDC numbers look like 12345-P, 1234-S, 56789-N (digits, a dash, a province letter). Accept with or without dash.
REG = re.compile(r"^\d{3,7}-?[A-Za-z]{0,2}$")


def record(kb_path: str, ids: list[str], by: str, when: str) -> dict:
    """Mark entries Approved for their current wording (no signed record; kept for the 2.3.0 vetting run)."""
    kb = KB.load(kb_path)
    done, unknown = [], []
    for eid in ids:
        e = kb.by_id.get(eid)
        if not e:
            unknown.append(eid)
            continue
        e.review = {"status": "Approved", "comment": f"Vetted by {by} on {when} (recorded with record_vetting.py)",
                    "reviewed_hash": e.content_hash()}
        done.append(eid)
    kb.save(kb_path)
    return {"approved": done, "unknown": unknown, "counts": KB.load(kb_path).counts()}


def check_signer(doctor: str, reg: str, when: str) -> None:
    if len(doctor.strip()) < 5 or not re.search(r"[A-Za-z؀-ۿ]{2,}", doctor):
        raise ValueError("--doctor must be the doctor's full name")
    if not REG.match(reg.strip()):
        raise ValueError("--reg must be the doctor's PMDC registration number, e.g. 12345-S")
    if date.fromisoformat(when) > date.today():
        raise ValueError("--date cannot be in the future")


def record_signed(kb_path: str, ids: list[str], doctor: str, reg: str, when: str,
                  out_dir: str | None = None, decisions: dict[str, str] | None = None) -> dict:
    """Approve entries for their current wording and write a checkable record of exactly what was approved.
    decisions: optional {id: "Approved" | "Needs change"}; default Approved."""
    check_signer(doctor, reg, when)
    decisions = decisions or {}
    kb = KB.load(kb_path)
    stem = f"{when}_{re.sub(r'[^0-9A-Za-z-]', '', reg)}"
    rows, unknown = [], []
    for eid in ids:
        e = kb.by_id.get(eid)
        if not e:
            unknown.append(eid)
            continue
        decision = decisions.get(eid, "Approved")
        h = e.content_hash()
        if decision == "Approved":
            e.review = {"status": "Approved", "reviewed_hash": h,
                        "comment": f"Approved by {doctor} (PMDC {reg}) on {when}; record vetting_records/{stem}.json"}
        else:
            e.review = {"status": "Needs change", "reviewed_hash": "",
                        "comment": f"Needs change per {doctor} (PMDC {reg}) on {when}"}
        rows.append({"id": eid, "decision": decision, "content_hash": h, "wording": e.answers})
    kb.save(kb_path)
    rec = {"doctor": doctor.strip(), "pmdc_registration": reg.strip(), "date": when, "kb": Path(kb_path).name,
           "entries": rows}
    rec["record_sha256"] = hashlib.sha256(json.dumps(rec, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    rec["signed_scan"] = ""
    folder = Path(out_dir) if out_dir else Path(kb_path).parent / "vetting_records"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{stem}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (folder / f"{stem}.txt").write_text(sheet(rec), encoding="utf-8")
    return {"record": str(folder / f"{stem}.json"), "approved": [r["id"] for r in rows if r["decision"] == "Approved"],
            "unknown": unknown, "counts": KB.load(kb_path).counts()}


def record_intact(rec: dict) -> bool:
    """True if nothing in the record was changed after it was written (the scan's file name may be filled in)."""
    body = {k: v for k, v in rec.items() if k not in ("record_sha256", "signed_scan")}
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode()).hexdigest() == rec.get("record_sha256")


def sheet(rec: dict) -> str:
    lines = ["REHNUMA KNOWLEDGE BASE: DOCTOR SIGN-OFF", "",
             f"Doctor: {rec['doctor']}    PMDC registration: {rec['pmdc_registration']}    Date: {rec['date']}",
             f"Record SHA-256: {rec['record_sha256']}", "",
             "I have read each answer below in the wording shown and give the decision written beside it.", ""]
    for r in rec["entries"]:
        lines += [f"[{r['id']}]  Decision: {r['decision']}   (hash {r['content_hash']})"]
        for lang in ("ro", "ur", "sd", "en"):
            lines += [f"  {lang}: " + (r["wording"].get(lang) or "").replace("\n", "\n      ")]
        lines += [""]
    lines += ["", "Signature: ______________________    Date: ____________    Stamp:", ""]
    return "\n".join(lines)


def unrecorded(kb_path: str, records_dir: str | None = None) -> list[str]:
    """Approved entries whose current wording is not approved in any intact signed record."""
    folder = Path(records_dir) if records_dir else Path(kb_path).parent / "vetting_records"
    signed = set()
    for f in sorted(folder.glob("*.json")) if folder.exists() else []:
        rec = json.loads(f.read_text(encoding="utf-8"))
        if record_intact(rec):
            signed |= {(r["id"], r["content_hash"]) for r in rec.get("entries", []) if r.get("decision") == "Approved"}
    kb = KB.load(kb_path)
    return [e.id for e in kb.entries if e.approved() and (e.id, e.content_hash()) not in signed]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--doctor", help="the doctor's full name")
    ap.add_argument("--reg", help="the doctor's PMDC registration number")
    ap.add_argument("--date", help="when, YYYY-MM-DD")
    ap.add_argument("--from-file", help="a file with one entry ID per line")
    ap.add_argument("--kb", default="kb/knowledge_base.json")
    ap.add_argument("--check", action="store_true", help="list approved answers without a signed record")
    a = ap.parse_args()
    if a.check:
        missing = unrecorded(a.kb)
        print(f"{len(missing)} approved answers have no signed record" + (": " + ", ".join(missing) if missing else ""))
        sys.exit(1 if missing else 0)
    if not (a.doctor and a.reg and a.date):
        sys.exit("Give --doctor, --reg and --date")
    ids = list(a.ids)
    if a.from_file:
        ids += [ln.strip() for ln in Path(a.from_file).read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not ids:
        sys.exit("Give entry IDs or --from-file")
    try:
        r = record_signed(a.kb, ids, a.doctor, a.reg, a.date)
    except ValueError as e:
        sys.exit(str(e))
    c = r["counts"]
    print(f"Recorded {len(r['approved'])} in {r['record']}. Approved now: {c['approved']} of {c['entries']} "
          f"(danger messages: {c['urgent_approved']} of {c['urgent']})")
    print("Print the .txt beside it, have the doctor sign it, and keep the scan with the record.")
    if r["unknown"]:
        print("Unknown IDs:", ", ".join(r["unknown"]))
