"""Personen der Kirchenbücher (Trub, Kallnach, Luthern) ↔ Einheiten in Vernetzte Schweiz.

    python scripts/kirchenbuecher_link.py ORDNER   # mit den Repos *-kirchenbuecher-data
    → links/kirchenbuecher_personen.csv, data/norm/kirchenbuecher_stats.json

Gesucht wird in den Repos der Kirchenbücher (scripts/link_vs.py): Ein Paar aus Ehe- oder Taufbuch steht mit
beiden Familiennamen, dem Vornamen und dem Heimatort im Adressbuch. Dieses Skript übernimmt das
Ergebnis (links/vernetzte_schweiz.json) und ordnet die Einträge über ihre ID der **heutigen** Einheit
zu; nach einem Neubau der Einheiten genügt darum ein neuer Lauf (docs/kirchenbuecher.md).
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NORM, ROOT, open_csv, write_csv  # noqa: E402

OUT = ROOT / "links" / "kirchenbuecher_personen.csv"
# Seite: thodel.github.io/<repo>/
PARISHES = {"trub": "trub-kirchenbuecher-data", "kallnach": "kallnach-kirchenbuecher-data", "luthern": "luzern-kirchenbuecher-data"}
FIELDS = ["pfarrei", "entity_id", "person", "name", "partner", "heirat", "stufe", "beleg", "quelle", "eintraege"]
TIERS = {"sicher": 0, "wahrscheinlich": 1, "möglich": 2}


def rows(links: list[dict], names: dict[str, str], partners: dict[str, str], entity: dict[str, str]) -> list[dict]:
    """Eine Zeile je Person und Einheit; Einträge ohne Einheit fallen weg, die beste Stufe gilt."""
    out: dict[tuple[str, str], dict] = {}
    for x in links:
        for _, rid, _ in x["r"]:
            eid = entity.get(rid)
            if not eid:
                continue
            r = out.setdefault((eid, x["p"]), {
                "entity_id": eid, "person": x["p"], "name": names[x["p"]], "partner": partners.get(x["p"], ""),
                "heirat": x["ym"] if x["q"] == "ab" and x.get("h", True) else "", "stufe": x["g"], "beleg": "; ".join(x["why"]),
                "quelle": x["q"], "eintraege": []})
            if TIERS[x["g"]] < TIERS[r["stufe"]]:
                r["stufe"], r["beleg"] = x["g"], "; ".join(x["why"])
            r["eintraege"].append(rid)
    for r in out.values():
        r["eintraege"] = " ".join(sorted(set(r["eintraege"])))
    return sorted(out.values(), key=lambda r: (r["entity_id"], TIERS[r["stufe"]], r["person"]))


def parish(src: Path) -> tuple[list[dict], set[str]]:
    links = json.loads((src / "links" / "vernetzte_schweiz.json").read_text(encoding="utf-8"))
    persons = {p[0]: " ".join(x for x in (p[1], p[2]) if x)
               for p in json.loads((src / "site" / "data" / "persons.json").read_text(encoding="utf-8"))}
    detail = json.loads((src / "site" / "data" / "person.json").read_text(encoding="utf-8"))
    partners = {}
    for x in links:
        # Partner aus der Trauung, auf die sich der Beleg stützt
        for kind, other, entries in detail[x["p"]]["rel"]:
            if kind == "partner" and x["ev"] in entries:
                partners[x["p"]] = persons[other]
    want = {rid for x in links for _, rid, _ in x["r"]}
    entity = {r["record_id"]: r["entity_id"] for r in open_csv(ROOT / "links" / "entities.csv.gz") if r["record_id"] in want}
    out = rows(links, persons, partners, entity)
    return out, want - set(entity)


def main() -> None:
    allrows, stats = [], {}
    for name, repo in PARISHES.items():
        out, lost = parish(Path(sys.argv[1]).expanduser() / repo)
        allrows += [{"pfarrei": name, **r} for r in out]
        stats[name] = {"einheiten": len({r["entity_id"] for r in out}), "personen": len({r["person"] for r in out}),
                       "stufen": dict(Counter(r["stufe"] for r in out)), "ohne_einheit": len(lost)}
    write_csv(OUT, FIELDS, allrows)
    (NORM / "kirchenbuecher_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(stats)


if __name__ == "__main__":
    main()
