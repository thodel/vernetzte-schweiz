"""Migration nach 1914 (M11): Orte der Neulesung 1938–1950 auflösen → .cache/ptt_orte_vlm.csv.gz.

    python scripts/ptt_orte_vlm.py <ptt-vlm-1938-1950/tables>

Die Neulesung nennt den Ort je Eintrag (`heading`: die Ortsüberschrift, unter der er steht; `locality`: ein Ortsteil, wo
gedruckt) und hat ihn am Seitenbild geprüft (`place_status`; «check:…» heisst ungeklärt, solche Orte gelten als unsicher). Anders als in Charge B
gibt es keine übertragenen Überschriften; es bleibt, den gedruckten Ort einer Gemeinde zum Stichtag 1.1.1914 zuzuordnen.
Das macht der Resolver der Vernetzten Schweiz (`places.Resolver`, Gemeindeverzeichnis 1914 und Ortschaftenverzeichnis),
je gedrucktem Ort und Band einmal. Eingemeindungen nach 1914 (Zürich 1934) bleiben so getrennt.

Ausgabe je Eintrag wie scripts/ptt_orte_b.py, dazu lat/lon; Zusammenfassung in data/norm/ptt_orte_vlm_1938_1950.json.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from common import CACHE, NORM  # noqa: E402
from places import Gazetteer, Resolver, municipality_of_locality, split_locality  # noqa: E402
from ptt_reihen import STAND  # noqa: E402

csv.field_size_limit(10**9)
VORWAHL = re.compile(r"\s+(0\d{2,3})\s*$")
# Fernkennzahl → Kantone ihres Netzes (ungefähr, Stand 1940er-Jahre): trennt gleichnamige Orte («WIL 073» ist Wil SG,
# «GOSSAU 051» Gossau ZH). Nur als Hinweis; bleiben zwei Orte im Netz, bleibt der Ort offen.
NETZ_KANTONE = {
    "021": "VD", "022": "GE VD", "024": "VD", "025": "VD VS", "026": "VS", "027": "VS", "028": "VS", "029": "FR",
    "031": "BE", "032": "BE SO", "033": "BE", "034": "BE", "035": "BE", "036": "BE", "037": "FR", "038": "NE",
    "039": "NE BE", "041": "LU NW OW", "042": "ZG", "043": "SZ", "044": "UR", "045": "LU", "051": "ZH", "052": "ZH TG",
    "053": "SH", "054": "TG", "055": "SG SZ ZH GL", "056": "AG", "057": "AG", "058": "GL", "061": "BS BL AG SO", "062": "SO AG",
    "063": "BE", "064": "AG", "065": "SO", "066": "BE", "071": "SG AR AI TG", "072": "TG", "073": "SG TG", "081": "GR",
    "082": "GR", "083": "GR", "084": "GR", "085": "SG", "086": "GR", "091": "TI", "092": "TI", "093": "TI", "094": "TI",
}
ALIAS = [(re.compile(r"^(BIENNE|Bienne|Biel|BIEL)$"), "Biel BE"),
         (re.compile(r"^Muri\s+(?:b(?:ei)?\.?\s+)?Bern$", re.I), "Muri bei Bern, BE"), (re.compile(r"^Pt-"), "Petit-"), (re.compile(r"^Gd-"), "Grand-"),
         (re.compile(r"\s+[bB]\.\s*"), " ")]            # «Muri b. Bern» → «Muri Bern» (Kantonshinweis BE)
REGISTER = [re.compile(r"\((?:Bienne|Biel)\)"),            # «Biel Ca-Co (Bienne)»
            re.compile(r"(?:^|\s)[A-Z][a-z]?\s?-\s?[A-Z][a-z]?(?=\s|$)"),   # Registerbereich: «Vevey Ha-La», «K - N Kreuzlingen»
            re.compile(r"^[A-Z]\s+(?=\S{3})"),            # «S Thun»: Registerbuchstabe der Seite
            re.compile(r"\s+[A-Z](?:-[A-Z])?$"),          # «BRUGG S-Z», «Lugano C»
            re.compile(r"\s+(?:[IVX]+|\d{1,2})$")]       # «ZUG 4», Bandteile


LOCAL_KM = 10            # ein Ortsteil gilt nur so nah bei seiner Überschrift («Neudorf» unter St. Gallen ist nicht Neudorf LU)


def near(a: dict, b: dict) -> bool:
    if b["place_confidence"] not in SURE:
        return True                                       # Überschrift selbst offen: der Ortsteil ist der bessere Beleg
    if a.get("lat") in ("", None) or b.get("lat") in ("", None):
        return False
    la1, lo1, la2, lo2 = map(math.radians, (float(a["lat"]), float(a["lon"]), float(b["lat"]), float(b["lon"])))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h)) <= LOCAL_KM


def clean_heading(h: str) -> tuple[str, str]:
    """Überschrift ohne Vorwahl und Registerbuchstaben, mit bekannten Schreibweisen; dazu die Vorwahl."""
    h = h.strip()
    m = VORWAHL.search(h)
    code = m.group(1) if m else ""
    h = VORWAHL.sub("", h)
    for rx in REGISTER:
        h = rx.sub(" ", h).strip()
    for rx, rep in ALIAS:
        h = rx.sub(rep, h)
    return h.strip(), code
SURE = ("hoch", "mittel")
OUT = ["id", "year", "refcode", "page", "locality", "place_name", "hist_code_1914", "municipality_1914", "canton",
       "place_method", "place_confidence", "lat", "lon"]


def main() -> None:
    folder = Path(sys.argv[1])
    rows = []
    for path in sorted(folder.glob("P-260-1_*.tsv.gz")):
        band = re.match(r"P-260-1_(\w+?)_\d{4}", path.name).group(1)
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
                head = clean_heading(r["heading"])           # Stadtüberschriften tragen die Vorwahl: «ZÜRICH 051»
                rows.append((r["id"], int(r["year"]), r["refcode"], r["page"], head, (clean_heading(r["locality"])[0], ""),
                             r["place_status"], f"V{band}"))
    gaz = Gazetteer()
    res = Resolver(gaz)
    uniq = Counter()
    for *_, head, loc, _, ser in rows:
        uniq[(head, ser)] += 1
        if loc[0]:
            uniq[(loc, ser)] += 1
    for ((loc, _), ser), n in uniq.items():         # Kantons-Vorlieben je Band aus eindeutigen Orten
        cands, _ = gaz.candidates(split_locality(loc)[0])
        if len(cands) == 1:
            res.prior[ser][cands[0]["canton"]] += n
    resolved = {}
    for (loc, code), ser in uniq:
        out = dict(res.resolve(loc, ser, ""))
        hint = split_locality(loc)[1] if loc else ""
        if out["place_confidence"] in SURE and hint and out["canton"] != hint:
            # der Resolver übergeht den Kantonszusatz, wenn der Name eindeutig scheint («Muri BE» → Muri AG)
            out["place_confidence"] = "keine"
            out["place_method"] += ":kanton-widerspricht"
        if out["place_confidence"] in SURE and code in NETZ_KANTONE and out["canton"] not in NETZ_KANTONE[code].split():
            # Ort passt nicht zur Vorwahl («MURI 031» ist nicht Muri AG): neu mit den Kantonen des Netzes, sonst offen
            out["place_confidence"] = "keine"
            out["place_method"] += ":vorwahl-widerspricht"
        if out["place_confidence"] not in SURE and code in NETZ_KANTONE and loc:
            hits = []
            for kt in NETZ_KANTONE[code].split():
                o = res.resolve(f"{loc} {kt}", ser, "")
                if o["place_confidence"] in SURE:
                    hits.append(o)
            if len({o["hist_code_1914"] or o["place_name"] for o in hits}) == 1:
                out = dict(hits[0])
                out["place_method"] += ":vorwahl"
        municipality_of_locality(out, gaz)
        resolved[((loc, code), ser)] = out
    per = defaultdict(Counter)
    CACHE.mkdir(exist_ok=True)
    with gzip.open(CACHE / "ptt_orte_vlm.csv.gz", "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(OUT)
        for i, y, ref, page, head, loc, status, ser in rows:
            o = resolved[(head, ser)]
            ol = resolved.get((loc, ser)) if loc[0] else None
            if ol and ol["place_confidence"] in SURE and near(ol, o):
                o = ol                                    # Ortsteil, der eine eigene Gemeinde 1914 ist (Feldmeilen → Meilen)
            o = dict(o)
            if status.startswith("check"):
                o["place_confidence"] = "unsicher"
                o["place_method"] += ":ortspruefung-offen"
            w.writerow([i, y, ref, page, loc[0] or head[0]] + [o.get(f, "") for f in OUT[5:]])
            per[y][o["place_confidence"]] += 1
    unresolved = Counter()
    for (loc, ser), n in uniq.items():
        if resolved[(loc, ser)]["place_confidence"] not in ("hoch", "mittel"):
            unresolved[loc[0]] += n
    out = {"stand": STAND, "zeilen": len(rows), "orte_gedruckt": len({loc[0] for loc, _ in uniq}),
           "konfidenz_je_jahr": {y: dict(c) for y, c in sorted(per.items())},
           "nicht_aufgeloest_haeufigste": unresolved.most_common(40)}
    with open(NORM / "ptt_orte_vlm_1938_1950.json", "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    for y, c in sorted(per.items()):
        t = sum(c.values())
        print(y, t, " ".join(f"{k} {v / t:.1%}" for k, v in sorted(c.items())))
    print(unresolved.most_common(15))


if __name__ == "__main__":
    main()
