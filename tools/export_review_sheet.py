"""Make the Excel sheet the doctor fills in.

    python3 tools/export_review_sheet.py                       # writes Rehnuma_KB_Medical_Review_Batch2.xlsx
    python3 tools/export_review_sheet.py kb/knowledge_base.json My_Sheet.xlsx

Red rows are danger sign messages: every red row must be Approved before the pilot.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402

from rehnuma.kb import KB  # noqa: E402

COLUMNS = ["ID", "Topic", "Danger message", "Example question", "Answer: English", "Answer: Roman Urdu", "Answer: Urdu",
           "Answer: Sindhi", "Picture card", "Content hash", "Current status", "Decision", "Doctor comment"]
WIDTHS = [16, 11, 10, 34, 48, 48, 48, 48, 12, 18, 14, 16, 40]
PLUM, PINK, RED, CREAM = "43334C", "FFE3EE", "F8C9CF", "F8F4EC"


def export(kb_path: str, out_path: str) -> int:
    kb = KB.load(kb_path)
    wb = Workbook()
    ws = wb.active
    ws.title = "Review"
    ws.append(COLUMNS)
    for i, w in enumerate(WIDTHS, 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF", name="Arial")
        c.fill = PatternFill("solid", fgColor=PLUM)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.freeze_panes = "B2"
    dv = DataValidation(type="list", formula1='"Approved,Needs change"', allow_blank=True)
    ws.add_data_validation(dv)
    for e in kb.entries:
        q = (e.questions.get("en") or e.questions.get("ro") or [""])[0] if not e.urgent else "(sent when this danger sign is detected)"
        status = "Approved" if e.approved() else ("Needs change" if e.status == "Needs change" else "Pending")
        ws.append([e.id, e.topic, "YES" if e.urgent else "", q, e.answers.get("en", ""), e.answers.get("ro", ""),
                   e.answers.get("ur", ""), e.answers.get("sd", ""), e.card or "", e.content_hash(), status,
                   "Approved" if e.approved() else "", e.review.get("comment", "")])
        r = ws.max_row
        dv.add(f"L{r}")
        fill = PatternFill("solid", fgColor=RED if e.urgent else (PINK if r % 2 else CREAM))
        for c in ws[r]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.font = Font(name="Arial", size=10)
            c.fill = fill
    info = wb.create_sheet("How to review")
    for line in ["Rehnuma medical review",
                 "1. Read each answer in every language you can. Red rows are danger sign messages.",
                 "2. In column L choose Approved, or Needs change and write what to change in column M.",
                 "3. Do not edit the answer text or the content hash in this sheet. Swift Hygiene edits the answers.",
                 "4. Save and send the file back to info@swift-industries.com.",
                 "Sindhi and Urdu wording should also be checked by a native speaker."]:
        info.append([line])
    info.column_dimensions["A"].width = 110
    info["A1"].font = Font(bold=True, size=14, name="Arial", color=PLUM)
    wb.save(out_path)
    return len(kb.entries)


if __name__ == "__main__":
    kb_path = sys.argv[1] if len(sys.argv) > 1 else "kb/knowledge_base.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "Rehnuma_KB_Medical_Review_Batch2.xlsx"
    n = export(kb_path, out)
    print(f"Wrote {out} with {n} entries for review.")
