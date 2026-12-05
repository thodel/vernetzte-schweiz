"""Migration nach 1914 (M11): Orte der Charge B 1911–1937 reparieren → .cache/ptt_orte_b.csv.gz.

    python scripts/ptt_orte_b.py

Charge B trägt den Ort als Überschrift, die beim Lesen auf die folgenden Zeilen übertragen wurde. Fällt eine Überschrift
aus, erben ganze Seiten den falschen Ort (1921 steht St. Gallen 3 740 Zeilen lang unter «Zwingensteinhub», 1936 Zürich
unter «Zuort»). Bis 1914 repariert das `places.resolve_all` (Läufe prüfen, Abonnenten über die Jahrgänge abstimmen
lassen, Namen je Seite vergleichen). Hier läuft derselbe Resolver über alle Jahrgänge 1911–1937 von Charge B zusammen;
die Neulesungen 1911–1914 (mit Seitenbild) gelten als verlässlich und stimmen mit.

Ausgabe je Eintrag: id, Jahr, Band, Seite, Überschrift wie gelesen, aufgelöster Ort (Gemeinde 1914), Methode, Konfidenz.
Zusammenfassung je Jahr in data/norm/ptt_orte_b_1911_1937.json.
"""
from __future__ import annotations

import csv
import gzip
import json
import os
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from common import CACHE, NORM  # noqa: E402
from parse_ptt import repair  # noqa: E402
from places import resolve_all  # noqa: E402
from ptt_reihen import STAND, raw  # noqa: E402

OUT = ["id", "year", "refcode", "page", "locality", "place_name", "hist_code_1914", "municipality_1914", "canton",
       "place_method", "place_confidence"]


def main() -> None:
    t = time.time()
    rows = raw()
    for r in rows:
        repair(r)
    stats = resolve_all(rows)
    for k, v in sorted(stats.items()):
        print(f"{k:40} {v:>9}")
    CACHE.mkdir(exist_ok=True)
    with gzip.open(CACHE / "ptt_orte_b.csv.gz", "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(OUT)
        for r in rows:
            w.writerow([r.get(f, "") for f in OUT])
    per = defaultdict(Counter)
    method = defaultdict(Counter)
    for r in rows:
        per[r["year"]][r["place_confidence"]] += 1
        method[r["year"]][r["place_method"].split(":")[0]] += 1
    out = {"stand": STAND, "zeilen": len(rows),
           "konfidenz_je_jahr": {y: dict(c) for y, c in sorted(per.items())},
           "methode_je_jahr": {y: dict(c) for y, c in sorted(method.items())}}
    with open(NORM / "ptt_orte_b_1911_1937.json", "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"{len(rows)} Zeilen in {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
