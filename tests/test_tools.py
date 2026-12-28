import sys
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from conftest import Chat  # noqa: E402
from rehnuma.db import DB  # noqa: E402
from rehnuma.kb import KB  # noqa: E402
from tools.export_review_sheet import export  # noqa: E402
from tools.import_review import import_review  # noqa: E402
from tools.needs_map import build  # noqa: E402


def test_review_round_trip(kb_copy, tmp_path):
    sheet = tmp_path / "review.xlsx"
    n = export(str(kb_copy), str(sheet))
    wb = load_workbook(sheet)
    ws = wb["Review"]
    head = [c.value for c in ws[1]]
    d, c = head.index("Decision") + 1, head.index("Doctor comment") + 1
    for r in range(2, ws.max_row + 1):
        eid = ws.cell(r, 1).value
        if eid == "p_pain":
            ws.cell(r, d).value = "Approved"
        if eid == "p_food":
            ws.cell(r, d).value = "Needs change"
            ws.cell(r, c).value = "Mention dates"
    wb.save(sheet)
    res = import_review(str(sheet), str(kb_copy))
    assert res["approved"] == ["p_pain"] and res["needs_change"] == [("p_food", "Mention dates")]
    kb = KB.load(str(kb_copy), approved_only=True)
    assert kb.by_id["p_pain"].approved() and not kb.by_id["p_food"].approved()
    assert n == len(kb.entries)


def test_danger_rows_are_red(kb_copy, tmp_path):
    sheet = tmp_path / "review.xlsx"
    export(str(kb_copy), str(sheet))
    ws = load_workbook(sheet)["Review"]
    reds = [ws.cell(r, 1).value for r in range(2, ws.max_row + 1) if ws.cell(r, 3).value == "YES"]
    assert "danger_common" in reds and ws.cell(2 + [ws.cell(r, 1).value for r in range(2, ws.max_row + 1)].index(reds[0]), 1).fill.fgColor.rgb.endswith("F8C9CF")


def test_stale_approval_is_skipped(kb_copy, tmp_path):
    sheet = tmp_path / "review.xlsx"
    export(str(kb_copy), str(sheet))
    kb = KB.load(str(kb_copy))
    kb.by_id["p_pain"].answers["en"] += " Changed."
    kb.save()
    wb = load_workbook(sheet)
    ws = wb["Review"]
    d = [c.value for c in ws[1]].index("Decision") + 1
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, 1).value == "p_pain":
            ws.cell(r, d).value = "Approved"
    wb.save(sheet)
    assert import_review(str(sheet), str(kb_copy))["stale"] == ["p_pain"]


def test_needs_map_merges_small_districts(settings, kb, tmp_path):
    import random

    from rehnuma.engine import Engine
    from rehnuma.wallet import DemoWallet
    dbp = tmp_path / "r.db"
    db = DB(str(dbp))
    eng = Engine(settings, db, kb, DemoWallet(db), rng=random.Random(1))
    for i in range(6):
        c = Chat(eng, f"9230000000{i:02d}")
        c.join("Karachi")
        c.say("period mein dard")
    Chat(eng, "923000000099").join("Thatta")
    r = build(str(dbp), str(tmp_path / "out"))
    csv_text = (tmp_path / "out" / "needs_by_district.csv").read_text()
    assert "Karachi,6" in csv_text and "Other,1" in csv_text and "Thatta" not in csv_text
    assert "Women who joined: 7" in (tmp_path / "out" / "pilot_summary.md").read_text()
    assert r["women"] == 7
