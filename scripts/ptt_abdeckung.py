"""Migration nach 1914 (M11, Vorbereitung): Welche Telefonbücher liegen für welches Jahr vor?

    python scripts/ptt_abdeckung.py b    <PTT_phonebook_data_tsv/tsv>          > b.json     # OCR, Charge B 1911–1937
    python scripts/ptt_abdeckung.py vlm  <ptt-vlm-1938-1950/tables> [<…1911-1937/tables>] > vlm.json
    python scripts/ptt_abdeckung.py merge b.json vlm.json            # → data/norm/ptt_abdeckung_1950.json
    python scripts/ptt_abdeckung.py site                             # → site/data/nach1914.json (Pages-Workflow)

Je Jahr und Band (Teil des Landes: 1, 2, 2a, 2b, 2c, 3, 3a, 3b) die Zahl der Einträge und je Ort (wie gedruckt, normalisiert)
die Zahl der Einträge. Eine Lücke in einer Personenreihe zählt später nur, wo der Ort im fehlenden Jahr vorliegt; fehlt der
ganze Band (1931 Band 1 in Charge B) oder ist er nur zum Teil gelesen, ist es keine Lücke der Person, sondern der Quelle.
"""
import csv
import glob
import gzip
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

csv.field_size_limit(10**9)
FILE = re.compile(r"P-260-1_(\w+?)_(\d{4})")


def place(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()


def scan(rows, out):
    for band, year, loc in rows:
        out["band"][year][band] += 1
        if loc:
            out["ort"][year][place(loc)] += 1


def b(folder):
    def rows():
        for f in sorted(glob.glob(os.path.join(folder, "b*.tsv"))):
            with open(f, encoding="utf-8", errors="replace") as fh:
                for r in csv.DictReader(fh, delimiter="\t"):
                    m = FILE.search(r["File"] or "")
                    if m:
                        yield m.group(1), r["Year"], r["Locality"]
    return rows()


def vlm(*folders):
    def rows():
        for folder in folders:
            for f in sorted(glob.glob(os.path.join(folder, "*.tsv.gz"))):
                band, year = FILE.search(f).groups()
                with gzip.open(f, "rt", encoding="utf-8") as fh:
                    for r in csv.DictReader(fh, delimiter="\t"):
                        if r.get("type", "person") not in ("amt", "werbung"):
                            yield band, year, r["locality"]
    return rows()


def site():
    root = os.path.join(os.path.dirname(__file__), "..")
    cov = json.load(open(os.path.join(root, "data", "norm", "ptt_abdeckung_1950.json")))
    rows = json.load(open(os.path.join(root, "data", "norm", "ptt_reihen_vlm_1938_1950.json")))
    mig = json.load(open(os.path.join(root, "data", "norm", "ptt_migration_vlm_1938_1950.json")))
    # Lücken der Reihen 1938–1950 (scripts/ptt_reihen.py vlm): 0 und 1 fehlende Jahre verbunden, ab 2 getrennt
    luecken = [list(x) for x in rows["luecken"]] + [[2, rows["getrennt_ab_2"]]]
    out = {"band": {k: v["band"] for k, v in cov.items()},
           "orte": {k: {y: len(o) for y, o in v["ort"].items()} for k, v in cov.items()},
           "luecken": luecken, "personen": rows["personen_je_jahr"], "reihen": rows["reihen"], "stand": rows["stand"],
           "migration": {k: mig[k] for k in ("stand", "uebergaenge", "personen", "stufen", "je_jahr", "perioden", "distanz",
                                              "kantonswechsel_prozent", "frauen_prozent", "dr_prof_prozent", "stroeme",
                                              "gewinn", "verlust", "stichprobe")}}
    with open(os.path.join(root, "site", "data", "nach1914.json"), "w") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))


def main():
    kind = sys.argv[1]
    if kind == "site":
        return site()
    if kind == "merge":
        res = {}
        for name, path in (("b", sys.argv[2]), ("vlm", sys.argv[3])):
            res[name] = json.load(open(path))
        json.dump(res, open(os.path.join(os.path.dirname(__file__), "..", "data", "norm", "ptt_abdeckung_1950.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        return
    out = {"band": defaultdict(Counter), "ort": defaultdict(Counter)}
    scan(b(sys.argv[2]) if kind == "b" else vlm(*sys.argv[2:]), out)
    json.dump({"band": {y: dict(c) for y, c in sorted(out["band"].items())},
               "ort": {y: {k: v for k, v in c.items() if v >= 3} for y, c in sorted(out["ort"].items())}},
              sys.stdout, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
