"""Make rehnuma/admin/map.json (outlines for the dashboard maps) from Natural Earth (public domain).

Run once; the result ships with the code. Needs: pip install shapely
  python -m tools.build_map ne_10m_admin_1_states_provinces.geojson ne_110m_admin_0_countries.geojson
Files: https://github.com/nvkelso/natural-earth-vector/tree/master/geojson
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

OUT = Path(__file__).resolve().parent.parent / "rehnuma" / "admin" / "map.json"

# Natural Earth names -> names used today. FATA joined Khyber Pakhtunkhwa in 2018.
PROVINCES = {"Sind": "Sindh", "Punjab": "Punjab", "Baluchistan": "Balochistan", "K.P.": "Khyber Pakhtunkhwa",
             "F.A.T.A.": "Khyber Pakhtunkhwa", "F.C.T.": "Islamabad", "Northern Areas": "Gilgit-Baltistan",
             "Azad Kashmir": "Azad Kashmir"}


def rings(geom, digits: int) -> list:
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    out = []
    for p in polys:
        coords = [[round(x, digits), round(y, digits)] for x, y in p.exterior.coords]
        if len(coords) >= 4:
            out.append(coords)
    return out


def main(adm1_path: str, adm0_path: str) -> None:
    adm1 = json.loads(Path(adm1_path).read_text(encoding="utf-8"))
    parts: dict[str, list] = {}
    for f in adm1["features"]:
        p = f["properties"]
        if p.get("adm0_a3") == "PAK" and p["name"] in PROVINCES:
            parts.setdefault(PROVINCES[p["name"]], []).append(shape(f["geometry"]))
    provinces = []
    for name, geoms in parts.items():
        g = unary_union(geoms).buffer(0).simplify(0.03, preserve_topology=True)
        provinces.append({"name": name, "rings": rings(g, 2)})
    adm0 = json.loads(Path(adm0_path).read_text(encoding="utf-8"))
    countries = []
    for f in adm0["features"]:
        p = f["properties"]
        if p.get("ISO_A2_EH") == "AQ" or p.get("CONTINENT") == "Antarctica":
            continue
        g = shape(f["geometry"]).simplify(0.2, preserve_topology=True)
        countries.append({"iso": p.get("ISO_A2_EH") or p.get("ISO_A2"), "name": p.get("NAME"), "rings": rings(g, 1)})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"source": "Natural Earth (public domain)", "provinces": provinces,
                               "countries": countries}, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB): {len(provinces)} provinces, {len(countries)} countries")


if __name__ == "__main__":
    main(*sys.argv[1:3])
