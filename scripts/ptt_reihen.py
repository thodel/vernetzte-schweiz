"""Migration nach 1914 (M11), Schritt 1–3: Abonnentenreihen aus den Telefonbüchern, Jahr für Jahr.

    python scripts/ptt_reihen.py            # Charge B 1911–1937 (1911–1914 aus den Neulesungen in data/override/ptt)
    python scripts/ptt_reihen.py vlm <ptt-vlm-1938-1950/tables>   # Neulesung 1938–1950 (Ort je Eintrag geprüft)

Für die Neulesung gilt die Abdeckung je gedrucktem Ort statt je Band (die Bände 2 und 3 teilen sich 1947 in 2a/2b, 3a/3b).

Eine **Reihe** ist ein Abonnent (Person) über die Jahre. Die Ortsspalte von Charge B taugt dafür nicht (falsch gelesene
Ortsüberschriften gelten seitenweise weiter); verbunden wird darum über die ganze Schweiz, der Ort ist nur Angabe.
Ortswechsel (Schritt 4) brauchen verlässliche Orte, also die Tabellen der Neulesung. Belege, stärkste zuerst:

  nummer   gleiche Rufnummer, Familienname gleich oder eine Lesevariante (fuzzy.dist, gleicher Anfangsbuchstabe)
  adresse  gleicher Familienname, verträgliche Initiale, gleiche Strasse und Hausnummer
  name     gleicher Familienname und gleiche Initiale, in der Schweiz im alten und im neuen Jahr je genau einmal,
           dazu gleicher Ort (wie gedruckt) oder gleiches erstes Berufswort

Eine Reihe sucht ihren Nachfolger bis zu MAX_SPAN Jahre später. Fehlende Jahre zählen nur als Lücke der Person, wo
der Band im fehlenden Jahr vorliegt (SEEN_SHARE seiner üblichen Einträge, wie M10); sonst ist es eine Lücke der Quelle.
Eine Lücke der Person ab zwei Jahren wird nicht verbunden: die beiden Teile stehen als Paar in .cache/ptt_luecken_b.csv.gz.

Ausgabe: data/norm/ptt_reihen_b_1911_1937.json (Zahlen), .cache/ptt_reihen_b.csv.gz (je Eintrag die Reihe),
.cache/ptt_luecken_b.csv.gz (Paare mit Lücke ≥ 2).
"""
from __future__ import annotations

import csv
import gzip
import json
import os
import re
import statistics
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from common import CACHE, NORM, ROOT, config  # noqa: E402
from fuzzy import dist, fkey, threshold  # noqa: E402
import parse_ptt  # noqa: E402
from parse_ptt import parse_all, repair  # noqa: E402

csv.field_size_limit(10**9)
YEARS = range(1911, 1938)
OVERRIDE_UPTO = 1914     # bis hier ersetzen die Neulesungen (data/override/ptt) die Bände von Charge B
MAX_SPAN = 7             # Jahre zwischen zwei Einträgen einer Reihe (bis 6 fehlende Jahre)
SEEN_SHARE = 0.5         # Band liegt in einem Jahr vor, wenn er so viele Einträge hat wie … seines Medians (±3 Jahre)
STAND = "15.12.2026"
# Zweitzeilen und Einrichtungen, die der Zerleger als Familiennamen liest («Wohng. | Anshelmstr. 16»)
NOT_NAME = {"wohng", "wohnung", "privatwohng", "wohnhaus", "appart", "app", "domic", "domicile", "domicilio", "privat",
            "bureau", "büro", "magasin", "magazine", "magazzeno", "atelier", "lager", "lagerhaus", "lagerplatz", "laden",
            "depot", "depotchef", "entrepôts", "filiale", "fabrication", "garage", "stallung", "stallungen", "werkst",
            "werkstätte", "werkstätten", "wohnungsamt", "geschäftsleitung", "départ"}


def occ_key(occ: str) -> str:
    return fkey(re.split(r"[ ,.;]", occ.strip(), maxsplit=1)[0])[:6] if occ else ""


def place(loc: str) -> str:
    loc = re.split(r"[(,]", loc or "")[0]
    loc = unicodedata.normalize("NFKD", loc).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", loc).strip()


def read(path: Path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        yield from csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)


def clean(v):
    return " ".join((v or "").split())


def raw() -> list[dict]:
    """Zeilen von Charge B 1911–1937 in Lesereihenfolge, Spalten wie ingest_ptt.py; 1911–1914 aus den Neulesungen."""
    cfg = config()["ptt"]
    repo = Path(os.environ.get("PTT_LOCAL") or cfg["local"]).expanduser()
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    diff = subprocess.run(["git", "-C", str(repo), "diff", "--quiet", cfg["commit"], head, "--", cfg["batch_b"]])
    if diff.returncode:
        sys.exit(f"Charge B im Checkout ({head[:12]}) weicht vom gepinnten Commit {cfg['commit'][:12]} ab.")
    overrides = {p.stem: p for p in sorted((ROOT / cfg["overrides"]).glob("*.tsv"))}
    rows = []

    def take(r, stem, n):
        year = clean(r.get("Year"))
        if not year.isdigit() or int(year) not in YEARS or not clean(r.get("EntityName1")):
            return
        rows.append({"id": f"ptt:{stem}:{n}", "batch": "B", "seq": n, "refcode": stem, "year": int(year),
                     "network": clean(r.get("Network")), "page": clean(r.get("Page")), "image": clean(r.get("Image")),
                     "name1": clean(r.get("EntityName1")), "name2": clean(r.get("EntityName2")),
                     "supplement": clean(r.get("Supplement")), "street": clean(r.get("Street")),
                     "locality": clean(r.get("Locality")), "phone": clean(r.get("PhoneNumber"))})

    for path in sorted(repo.glob(cfg["batch_b"])):
        n = Counter()
        for r in read(path):
            stem = clean(r.get("File"))
            if stem in overrides:
                continue
            n[stem] += 1
            take(r, stem, n[stem])
    for stem, path in overrides.items():
        for i, r in enumerate(read(path), start=1):
            take(r, stem, i)
    return rows


def load() -> list[dict]:
    rows = raw()
    for r in rows:
        repair(r)
    # parse_all schreibt seine Vornamenliste nach <ROOT>/data/ref/forenames.csv; die Liste der Vernetzten Schweiz (bis 1914)
    # darf dieser Lauf nicht überschreiben, darum nach .cache/reihen_b/data/ref/
    parse_ptt.ROOT = CACHE / "reihen_b"
    (parse_ptt.ROOT / "data" / "ref").mkdir(parents=True, exist_ok=True)
    try:
        parse_all(rows)
    finally:
        parse_ptt.ROOT = ROOT
    return rows


def load_vlm(folder: str) -> list[dict]:
    """Personenzeilen der Neulesung (ptt-phonebook-vlm, Tabellen je Band) als Einträge wie in main()."""
    from parse_ptt import street_key
    from ptt_orte_vlm import clean_heading
    recs = []
    for path in sorted(Path(folder).glob("P-260-1_*.tsv.gz")):
        band = re.match(r"P-260-1_(\w+?)_\d{4}", path.name).group(1)
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
                if r["type"] != "person" or not r["name1"] or r["name1"].lower().strip(".") in NOT_NAME:
                    continue
                s = fkey(r["name1"])
                p = place(clean_heading(r["heading"])[0] or r["locality"])   # Ortsüberschrift ohne Vorwahl und Register
                if not p or len(s) < 2:
                    continue
                n2 = r["name2"]
                given = n2[len(r["name1"]):].strip() if n2.startswith(r["name1"]) else n2.strip()
                given = re.sub(r"^(Frau|Fr\.|Wwe\.?|Mme|Mlle|Frl\.?|Dr\.?|Prof\.?)\s+", "", given)
                m = re.match(r"^(.*?)[\s,]+(\d{1,4}\s?[a-hA-H]?)\.?$", r["street"] or "")
                addr = f"{street_key(m.group(1))}|{m.group(2).replace(' ', '')}" if m else ""
                recs.append({"id": r["id"], "year": int(r["year"]), "band": band, "place": p, "surname": r["name1"],
                             "skey": s, "init": fkey(given)[:1], "phone": re.sub(r"\D", "", r["phone"]), "addr": addr,
                             "occ": r["supplement"][:40],
                             "line": " | ".join((r["name1"], given, r["supplement"], r["street"]))})
    return recs


def initial(r: dict) -> str:
    return (r["initials"] or "")[:1].lower()


def main() -> None:
    quelle = sys.argv[1] if len(sys.argv) > 1 else "b"
    if quelle == "vlm":
        return run(load_vlm(sys.argv[2]), "vlm", "1938_1950", "ort",
                   "Neulesung 1938–1950 mit qwen3.8-27b (ptt-phonebook-vlm, Tabellen v3-ABC-placecheck-3)")
    rows = load()
    band = re.compile(r"P-260-1_(\w+?)_\d{4}")
    recs = []
    for r in rows:
        if r["entity_type"] != "person" or not r["surname"] or r["surname"].lower() in NOT_NAME:
            continue
        p, s = place(r["locality"]), fkey(r["surname"])
        if not p or len(s) < 2:
            continue
        recs.append({"id": r["id"], "year": r["year"], "band": band.match(r["refcode"]).group(1), "place": p,
                     "surname": r["surname"], "skey": s, "init": initial(r), "phone": r["phone_norm"],
                     "addr": f"{r['street_key']}|{r['house_no']}" if r["street_key"] and r["house_no"] else "",
                     "occ": r["occupation"][:40], "line": " | ".join(x for x in (r["name1"], r["name2"], r["supplement"], r["street"]) if x)})
    del rows
    return run(recs, "b", "1911_1937", "band",
               "Charge B (DHBern/PTT_phonebook_data_tsv, tsv/b*.tsv); 1911–1914 aus den Neulesungen in data/override/ptt")


def run(recs: list[dict], tag: str, span: str, cover: str, quelle: str) -> None:
    """Reihen bilden; Abdeckung je Band (cover="band") oder je gedrucktem Ort (cover="ort")."""
    # Die Ortsspalte von Charge B ist unzuverlässig (falsch gelesene Ortsüberschriften gelten weiter, 1934 stehen 26 000
    # Einträge unter «durch die Telephonistin achten Zürich»). Darum: eine Gruppe für die ganze Schweiz, Abdeckung je Band.
    per = defaultdict(lambda: defaultdict(list))          # Gruppe → Jahr → Einträge
    for i, r in enumerate(recs):
        per["ch"][r["year"]].append(i)
    band_n = defaultdict(Counter)                         # Band oder Ort → Jahr → Einträge
    for r in recs:
        band_n[r[cover == "ort" and "place" or "band"]][r["year"]] += 1

    def seen(band: str, y: int) -> bool:
        counts = band_n[band]
        vals = [n for yy, n in counts.items() if yy != y and abs(yy - y) <= 3]
        if not vals:
            return False
        return counts.get(y, 0) >= SEEN_SHARE * statistics.median(vals)

    stats = Counter()
    gap_person, gap_source, lengths = Counter(), Counter(), Counter()
    stage_year = defaultdict(Counter)
    series_of, how_of = {}, {}
    pairs = []
    nseries = 0
    for p, years in per.items():
        open_: dict[int, int] = {}                        # Reihe → letzter Eintrag
        members = defaultdict(list)
        for y in sorted(years):
            idx = years[y]
            cand = {sid: last for sid, last in open_.items() if 0 < y - recs[last]["year"] <= MAX_SPAN}
            by_phone, by_addr, by_name = defaultdict(list), defaultdict(list), defaultdict(list)
            for sid, last in cand.items():
                q = recs[last]
                if len(q["phone"]) >= 2:
                    by_phone[(q["phone"], q["skey"][0])].append(sid)
                if q["addr"]:
                    by_addr[(q["skey"], q["addr"])].append(sid)
                by_name[(q["skey"], q["init"])].append(sid)
            here = Counter((recs[i]["skey"], recs[i]["init"]) for i in idx)
            used, match = set(), {}

            def best(sids):
                sids = [s for s in sids if s not in used]
                return max(sids, key=lambda s: recs[cand[s]]["year"]) if sids else None

            for i in idx:                                   # 1. Nummer
                r = recs[i]
                if len(r["phone"]) < 2:
                    continue
                ok = [s for s in by_phone.get((r["phone"], r["skey"][0]), ())
                      if dist(recs[cand[s]]["skey"], r["skey"]) <= threshold(r["skey"])
                      and (not r["init"] or not recs[cand[s]]["init"] or r["init"] == recs[cand[s]]["init"])]
                s = best(ok)
                if s is not None:
                    used.add(s)
                    match[i] = (s, "nummer")
            for i in idx:                                   # 2. Adresse
                r = recs[i]
                if i in match or not r["addr"]:
                    continue
                ok = [s for s in by_addr.get((r["skey"], r["addr"]), ())
                      if not r["init"] or not recs[cand[s]]["init"] or r["init"] == recs[cand[s]]["init"]]
                s = best(ok)
                if s is not None:
                    used.add(s)
                    match[i] = (s, "adresse")
            for i in idx:                                   # 3. Name, am Ort je genau einmal
                r = recs[i]
                if i in match or not r["init"]:
                    continue
                key = (r["skey"], r["init"])
                sids = [s for s in by_name.get(key, ()) if s not in used]
                if here[key] == 1 and len(by_name.get(key, ())) == 1 and sids and (
                        recs[cand[sids[0]]]["place"] == r["place"]
                        or (occ_key(r["occ"]) and occ_key(r["occ"]) == occ_key(recs[cand[sids[0]]]["occ"]))):
                    used.add(sids[0])
                    match[i] = (sids[0], "name")

            for i in idx:
                r = recs[i]
                if i in match:
                    sid, how = match[i]
                    last = recs[open_[sid]]
                    missing = [yy for yy in range(last["year"] + 1, y)]
                    person = [yy for yy in missing if seen(last["place" if cover == "ort" else "band"], yy)]
                    stats[f"verbunden {how}"] += 1
                    how_of[i] = how
                    stage_year[y][how] += 1
                    if len(person) >= 2:
                        nseries += 1
                        pairs.append({"ort_alt": last["place"], "ort_neu": r["place"], "luecke": len(person), "von": last["year"], "bis": y, "beleg": how,
                                      "alt": last["id"], "neu": r["id"], "zeile_alt": last["line"], "zeile_neu": r["line"]})
                        stats["getrennt (lücke ≥ 2)"] += 1
                        open_[nseries] = i
                        members[nseries].append(i)
                        del open_[sid]
                        continue
                    gap_person[len(person)] += 1
                    if len(missing) > len(person):
                        gap_source[len(missing) - len(person)] += 1
                    open_[sid] = i
                    members[sid].append(i)
                else:
                    nseries += 1
                    open_[nseries] = i
                    members[nseries].append(i)
                    stage_year[y]["neu"] += 1
        for sid, ix in members.items():
            lengths[len(ix)] += 1
            for i in ix:
                series_of[recs[i]["id"]] = sid

    CACHE.mkdir(exist_ok=True)
    with gzip.open(CACHE / f"ptt_reihen_{tag}.csv.gz", "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "year", "band", "place", "surname", "init", "phone", "addr", "reihe", "beleg", "zeile"])
        for i, r in enumerate(recs):
            w.writerow([r["id"], r["year"], r["band"], r["place"], r["surname"], r["init"], r["phone"], r["addr"],
                        series_of[r["id"]], how_of.get(i, ""), r["line"]])
    with gzip.open(CACHE / f"ptt_luecken_{tag}.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(pairs[0]) if pairs else ["ort"])
        w.writeheader()
        w.writerows(sorted(pairs, key=lambda x: (-x["luecke"], x["ort_alt"], x["von"])))

    out = {
        "stand": STAND,
        "quelle": quelle,
        "regeln": {"max_span": MAX_SPAN, "seen_share": SEEN_SHARE,
                   "belege": ["nummer", "adresse", "name"], "nur": "Personen, verbunden über die ganze Schweiz", "abdeckung": f"je {'gedrucktem Ort' if cover == 'ort' else 'Band'}"},
        "personen_je_jahr": sorted(Counter(r["year"] for r in recs).items()),
        "reihen": len(set(series_of.values())),
        "verbunden": {k.split()[1]: v for k, v in stats.items() if k.startswith("verbunden")},
        "beleg_je_jahr": {y: dict(c) for y, c in sorted(stage_year.items())},
        "luecken": sorted(gap_person.items()),
        "quellenluecken_ueberbrueckt": sorted(gap_source.items()),
        "getrennt_ab_2": stats["getrennt (lücke ≥ 2)"],
        "getrennt_nach_laenge": sorted(Counter(x["luecke"] for x in pairs).items()),
        "laengen": sorted(lengths.items()),
    }
    with open(NORM / f"ptt_reihen_{tag}_{span}.json", "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("beleg_je_jahr", "laengen")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
