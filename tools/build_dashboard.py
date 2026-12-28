"""Build the company dashboard page from tools/dashboard/page.tpl.html.

  python -m tools.build_dashboard              -> rehnuma/admin/index.html (live: reads /admin/api/data)
  python -m tools.build_dashboard --demo out.html   -> one self-contained page with made-up sample users

Run it after changing the template, geo.PLACES or map.json, then commit the result.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from rehnuma.geo import PLACES

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "dashboard"
ADMIN = ROOT / "rehnuma" / "admin"

LIVE_BOOT = """(async () => {
  const badge = document.getElementById("badge");
  try {
    const get = async url => { const r = await fetch(url, {cache: "no-store", credentials: "same-origin"}); if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); };
    const [m, d] = await Promise.all([get("/admin/map.json"), get("/admin/api/data")]);
    badge.textContent = "Live data, updated " + d.generated;
    start(m, d.users, d.visits, d.events);
  } catch (e) { badge.textContent = "Could not load the data (" + e.message + "). Reload the page."; }
})();"""

LIVE_NOTE = """<details><summary>About this data</summary>
    <p class="note">Read from the bot's encrypted database when the page opens; reload for fresh numbers. Activity covers the
    last 90 days. A woman counts as active on a day she sends at least one message (Pakistan time). District is the city she
    typed when she joined; country comes from her phone's dialling code. Phone numbers, names and messages are never kept.
    <a href="/admin/api/users.csv">Download every woman as CSV</a>.</p>
  </details>"""

DEMO_NOTE = """<details><summary>How this demo maps to the real bot</summary>
    <p class="note">All numbers here are generated in your browser from a fixed seed. The real page is served by the bot at
    <code>/admin</code> behind a password and reads the bot's encrypted database. The bot keeps the country of her dialling code
    (worked out before her number is turned into a code) and one "active today" record per woman per day; both are erased when
    she sends DELETE and by the automatic deletion. Districts come from the city she types when she joins.</p>
  </details>"""

FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" '
        'crossorigin>\n<link href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&display=swap" '
        'rel="stylesheet">')


def build(demo: bool) -> str:
    page = (SRC / "page.tpl.html").read_text(encoding="utf-8")
    places = json.dumps({k: list(v) for k, v in PLACES.items()})
    if demo:
        geo = json.loads((ADMIN / "map.json").read_text(encoding="utf-8"))
        boot = (SRC / "demo_data.js").read_text(encoding="utf-8").replace(
            "__MAP__", json.dumps({"provinces": geo["provinces"], "countries": geo["countries"]}, separators=(",", ":")))
        badge, note, font = "Demo with made-up sample data, not real users", DEMO_NOTE, FONT
    else:  # the live page loads nothing from outside the bot's server
        boot, badge, note, font = LIVE_BOOT, "Loading…", LIVE_NOTE, ""
    return (page.replace("__FONT__", font).replace("__BADGE__", badge).replace("__NOTE__", note)
            .replace("__PLACES__", places).replace("/*LOADER*/", "").replace("/*BOOT*/", boot))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", metavar="OUT", help="write the sample-data demo page here instead")
    a = ap.parse_args()
    out = Path(a.demo) if a.demo else ADMIN / "index.html"
    out.write_text(build(bool(a.demo)), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
