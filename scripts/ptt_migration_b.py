"""Migration nach 1914 (M11), Schritt 4: Ortswechsel aus den Telefonbüchern, mit Auswertungen.

    python scripts/ptt_reihen.py && python scripts/ptt_orte_b.py && python scripts/ptt_migration_b.py          # Charge B
    python scripts/ptt_reihen.py vlm T && python scripts/ptt_orte_vlm.py T && python scripts/ptt_migration_b.py vlm   # 1938–1950

Eingaben: die Reihen (`.cache/ptt_reihen_b.csv.gz`, Abonnenten über die Jahre, landesweit verbunden) und die
reparierten Orte (`.cache/ptt_orte_b.csv.gz`, Gemeinde 1914 je Eintrag mit Konfidenz).

Ein **Übergang** sind zwei aufeinanderfolgende Einträge einer Reihe. Er ist **beobachtbar**, wenn beide Orte sicher sind
(Konfidenz hoch oder mittel) und beide Gemeinden in beiden Jahren vorliegen (SEEN_SHARE ihres Medians der Nachbarjahre).
Charge B fehlen ganze Städte über Jahre (Zürich 1917–1929, Genf 1921–1928, Basel 1924–1930, Bern 1929–1931); wer dorthin
zieht oder von dort kommt, ist in diesen Jahren unsichtbar und zählt nicht, auch nicht als Bleiben.

Ein **Ortswechsel** ist ein beobachtbarer Übergang zwischen zwei Gemeinden (Stand 1.1.1914, Eingemeindungen zählen nicht).
Stufen:
  zuweisungsfehler verbunden über gleiche Nummer oder Adresse, oder Zusatz und Strasse fast gleich (SAME_REST): dieselbe
                  Zeile an zwei Orten, kein Umzug (wer umzieht, bekommt eine neue Nummer und meist eine neue Adresse)
  sicher          beide Orte mit Konfidenz hoch, mindestens NEAR_KM entfernt, keine Rückkehr
  wahrscheinlich  sonst mindestens NEAR_KM, keine Rückkehr
  nachbarort      unter NEAR_KM, oder beide Gemeinden gehören heute zur selben (Bern–Bümpliz): oft nur eine andere
                  Ortszuweisung derselben Zeile; nicht als Umzug gezählt
  hin_und_zurueck der nächste Eintrag steht innert RETURN_YEARS wieder am alten Ort: meist ein Fehler der Ortszuweisung
Als Umzug gezählt werden «sicher» und «wahrscheinlich».

Weil ein Umzug meist eine neue Nummer bringt, endet die Reihe am alten Ort. Der **Anschluss** verbindet darum das Ende
einer Reihe mit dem Anfang einer anderen ein bis MAX_JUMP Jahre später an einer anderen Gemeinde (beide Gemeinden liegen
vor): gleicher Familienname und dazu zwei von drei Belegen (ausgeschriebener Vorname gleich, erstes Berufswort gleich,
Familienname selten), eindeutig in beide Richtungen. Stufe «sicher» mit mindestens vier Punkten.

Ausgabe nach .cache/ (ptt_migration_<q>.json, migration_<q>.csv.gz). Charge B (b) erreicht in einer Textstichprobe rund
18 von 30 (Schwelle 80 %) und bleibt darum dort. Die Neulesung (vlm) erreicht 34 von 40; ihre Zahlen stehen zusätzlich in
data/norm/ptt_migration_vlm_1938_1950.json (für die Seite). Die Liste mit Namen bleibt in .cache, bis die Lizenz der Daten
nach 1914 entschieden ist.
Die Zahlen sind belegte Umzüge, eine Untergrenze: Der Anschluss verlangt Vorname und Beruf oder einen seltenen Namen.
"""
from __future__ import annotations

import csv
import difflib
import gzip
import json
import math
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from common import CACHE, NORM, ROOT, iter_csv, open_csv  # noqa: E402
from migration import NOT_PERSON, WIDOW, sex  # noqa: E402
from fuzzy import fkey  # noqa: E402
from ptt_reihen import STAND  # noqa: E402

SEEN_SHARE = 0.5
NEAR_KM = 5
RETURN_YEARS = 3
STICHPROBE_VLM = {"datum": "5.12.2026", "art": "Text (Zeile alt und neu), Seed 1950", "gezogen": 40, "plausibel": 34,
                  "fehler": ["gleichnamige Orte verwechselt (Wil SG/ZH, Reinach AG/BL)", "Organisation statt Person",
                             "häufiger Name mit anderem Beruf", "zwei unklar"]}
MAX_JUMP = 2             # Anschluss: Jahre zwischen letztem Eintrag am alten und erstem am neuen Ort
RARE = 3                 # Familienname höchstens so oft im Jahrgang: selten
SURE = ("hoch", "mittel")
COUNTED = ("sicher", "wahrscheinlich")
TITLE = re.compile(r"\b(Dr|Prof)\b\.?")
PERIODS = [("1912–1914", 1912, 1914), ("1915–1918", 1915, 1918), ("1919–1929", 1919, 1929), ("1930–1937", 1930, 1937),
           ("1939–1945", 1939, 1945), ("1946–1950", 1946, 1950)]
KM_BINS = [(5, 20), (20, 50), (50, 100), (100, 1000)]
FIELDS = ["reihe", "von_id", "nach_id", "jahr_von", "jahr_nach", "name", "von", "nach", "kanton_von", "kanton_nach",
          "km", "stufe", "beleg", "geschlecht", "zeile_von", "zeile_nach"]


def km(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def centroids() -> dict[str, tuple[float, float]]:
    """Mittelpunkt je Gemeinde 1914 aus den verorteten Telefonbuch-Einträgen 1911–1914 (wie M6/M10)."""
    g = defaultdict(lambda: [0.0, 0.0, 0])
    for r in iter_csv(NORM / "ptt_entries.csv.gz"):
        if r["lat"] and r["hist_code_1914"] and r["place_confidence"] in SURE:
            x = g[r["hist_code_1914"]]
            x[0] += float(r["lat"]); x[1] += float(r["lon"]); x[2] += 1
    return {m: (v[0] / v[2], v[1] / v[2]) for m, v in g.items()}


def gender(line: str) -> str:
    segs = line.split(" | ")
    given = segs[1] if len(segs) > 1 else ""
    if WIDOW.search(given) or WIDOW.search(segs[0]):
        return "f"
    return sex(given, segs[2] if len(segs) > 2 else "")


ADDRESS_FORM = re.compile(r"^(frau|fr|herr|hr|mme|mlle|madame|mademoiselle|m|wwe|witwe|vve|veuve|ved|frl|dr|prof|sig|sigra|signora)\.?$", re.I)
SAME_REST = 0.85         # Zeilenrest (Zusatz, Strasse) so ähnlich: dieselbe Zeile an zwei Orten, kein Umzug


def given_occ(line: str) -> tuple[str, str]:
    """Vorname (Schlüssel; eine Initiale als ein Buchstabe) und erstes Berufswort aus der Zeile «Name | Vorname | Zusatz | …».
    Anreden («Frau», «Mme», «Wwe.») sind kein Vorname."""
    segs = line.split(" | ")
    toks = [t for t in (segs[1].split() if len(segs) > 1 else []) if not ADDRESS_FORM.match(t)]
    tok = toks[0] if toks else ""
    g = fkey(tok)
    if tok.endswith(".") or len(g) <= 2:
        g = g[:1]
    return g, occ_word(segs[2]) if len(segs) > 2 else ""


TITLE_WORD = re.compile(r"^(dr|prof|frau|fr|frl|mme|mlle|m|herr|dipl|eidg|h|c|phil|med|jur|iur|rer|pol|ing|lic|sig|sigra)$", re.I)


def occ_word(occ: str) -> str:
    """Erstes Berufswort ohne Titel und Anrede: «Dr. prakt. Arzt» → «prakt», «Dr. Advokat» → «advoka»."""
    for w in re.split(r"[\s.,;]+", occ or ""):
        if w and not TITLE_WORD.match(w) and len(w) > 1:
            return fkey(w)[:6]
    return ""


def same_rest(a: str, b: str) -> bool:
    """Zusatz und Strasse beider Zeilen (ohne Name und Vorname) fast gleich: «Gutsbesitzer, Uetigen» an zwei Orten."""
    ra = fkey(" ".join(a.split(" | ")[2:]))
    rb = fkey(" ".join(b.split(" | ")[2:]))
    return len(ra) >= 6 and difflib.SequenceMatcher(None, ra, rb).ratio() >= SAME_REST


def compatible(a: str, b: str) -> bool:
    if not a or not b:
        return False
    return a == b if len(a) > 1 and len(b) > 1 else a[0] == b[0]


def main() -> None:
    q = sys.argv[1] if len(sys.argv) > 1 else "b"         # b: Charge B 1911–1937; vlm: Neulesung 1938–1950
    place = {}
    cen = centroids()
    pts = defaultdict(lambda: [0.0, 0.0, 0])
    for r in csv.DictReader(gzip.open(CACHE / f"ptt_orte_{q}.csv.gz", "rt")):
        if r["hist_code_1914"]:
            place[r["id"]] = (r["hist_code_1914"], r["municipality_1914"], r["canton"], r["place_confidence"])
            if r.get("lat") and r["place_confidence"] in SURE:
                x = pts[r["hist_code_1914"]]
                x[0] += float(r["lat"]); x[1] += float(r["lon"]); x[2] += 1
    for m, v in pts.items():                              # Gemeinden, die 1911–1914 kein Telefon hatten
        cen.setdefault(m, (v[0] / v[2], v[1] / v[2]))
    today = {r["hist_code"]: r["bfs_today"] for r in open_csv(ROOT / "data" / "ref" / "municipalities_1914.csv")}
    series = defaultdict(list)
    for r in csv.DictReader(gzip.open(CACHE / f"ptt_reihen_{q}.csv.gz", "rt")):
        if NOT_PERSON.search(r["surname"]):
            continue
        series[r["reihe"]].append((int(r["year"]), r["id"], r["surname"], r["zeile"], r["beleg"], r["phone"]))

    def same_today(a: str, b: str) -> bool:
        """Beide Gemeinden von 1914 gehören heute zur selben Gemeinde (Bümpliz → Bern 1919, Oerlikon → Zürich 1934)."""
        return bool(today.get(a)) and today.get(a) == today.get(b)

    first, last = min(e[0] for v in series.values() for e in v), max(e[0] for v in series.values() for e in v)

    cov = defaultdict(Counter)                     # Gemeinde → Jahr → sichere Personeneinträge
    for ents in series.values():
        for y, i, *_ in ents:
            p = place.get(i)
            if p and p[3] in SURE:
                cov[p[0]][y] += 1

    def present(m: str, y: int) -> bool:
        c = cov[m]
        if not c.get(y):
            return False
        vals = [n for yy, n in c.items() if yy != y and abs(yy - y) <= 3]
        return not vals or c[y] >= SEEN_SHARE * statistics.median(vals)

    trans = Counter()
    moves = []
    per_year = defaultdict(Counter)
    person_obs, person_moved = 0, 0
    obs_sex, mov_sex = Counter(), Counter()
    obs_title, mov_title = Counter(), Counter()
    unobservable = Counter()
    for sid, ents in series.items():
        ents.sort()
        n_obs = n_mov = 0
        for k in range(len(ents) - 1):
            (y1, i1, sn, l1, _, ph1), (y2, i2, _, l2, how, ph2) = ents[k], ents[k + 1]
            p1, p2 = place.get(i1), place.get(i2)
            if not (p1 and p2 and p1[3] in SURE and p2[3] in SURE):
                unobservable["ort unsicher"] += 1
                continue
            if not (present(p1[0], y1) and present(p1[0], y2) and present(p2[0], y1) and present(p2[0], y2)):
                unobservable["gemeinde fehlt in einem der Jahre"] += 1
                continue
            n_obs += 1
            trans["beobachtbar"] += 1
            per_year[y2]["beobachtbar"] += 1
            g = gender(l1)
            obs_sex[g or "?"] += 1
            obs_title[bool(TITLE.search(l1))] += 1
            if p1[0] == p2[0]:
                continue
            d = km(cen[p1[0]], cen[p2[0]]) if p1[0] in cen and p2[0] in cen else None
            back = any(e[0] - y2 <= RETURN_YEARS and place.get(e[1], ("",))[0] == p1[0] for e in ents[k + 2:k + 4])
            if how != "name" or (ph1 and ph1 == ph2) or same_rest(l1, l2):
                # gleiche Nummer oder Adresse an zwei Orten: dieselbe Zeile, nur anders zugewiesen. Wer umzieht,
                # bekommt eine neue Nummer (die Nummer gehört zur Zentrale); verbunden über die Nummer heisst also: geblieben
                tier = "zuweisungsfehler"
            elif back:
                tier = "hin_und_zurueck"
            elif (d is not None and d < NEAR_KM) or same_today(p1[0], p2[0]):
                tier = "nachbarort"
            elif p1[3] == p2[3] == "hoch":
                tier = "sicher"
            else:
                tier = "wahrscheinlich"
            per_year[y2][tier] += 1
            moves.append({"reihe": sid, "von_id": i1, "nach_id": i2, "jahr_von": y1, "jahr_nach": y2, "name": sn,
                          "von": p1[1], "nach": p2[1], "kanton_von": p1[2], "kanton_nach": p2[2],
                          "km": round(d, 1) if d is not None else "", "stufe": tier, "beleg": how, "geschlecht": g,
                          "zeile_von": l1, "zeile_nach": l2})
            if tier in COUNTED:
                n_mov += 1
                mov_sex[g or "?"] += 1
                mov_title[bool(TITLE.search(l1))] += 1
        if n_obs:
            person_obs += 1
            person_moved += n_mov > 0

    # Anschluss: Wer umzieht, bekommt eine neue Nummer; seine Reihe endet am alten Ort, am neuen beginnt eine neue.
    # Verbunden wird das Ende einer Reihe (Gemeinde A liegt im Folgejahr vor, die Person fehlt dort) mit dem Anfang einer
    # Reihe ein bis MAX_JUMP Jahre später an einer anderen Gemeinde B (B lag im Vorjahr vor, die Person fehlte dort).
    surname_n = Counter()
    for ents in series.values():
        for e in ents:
            surname_n[(fkey(e[2]), e[0])] += 1
    ends, starts = defaultdict(list), defaultdict(list)
    for sid, ents in series.items():
        y, i, sn, line, _, ph = ents[-1]
        p = place.get(i)
        if y < last and p and p[3] in SURE and present(p[0], y) and present(p[0], y + 1):
            ends[fkey(sn)].append((sid, y, i, sn, line, ph, p))
        y, i, sn, line, _, ph = ents[0]
        p = place.get(i)
        if y > first and p and p[3] in SURE and present(p[0], y) and present(p[0], y - 1):
            starts[fkey(sn)].append((sid, y, i, sn, line, ph, p))
    cand = defaultdict(list)                       # Ende → [(Punkte, Anfang)]
    back_of = defaultdict(list)
    for sk, es in ends.items():
        ss = starts.get(sk)
        if not ss or len(sk) < 3:
            continue
        for e in es:
            ge, oe = given_occ(e[4])
            for s in ss:
                if not (1 <= s[1] - e[1] <= MAX_JUMP) or s[6][0] == e[6][0] or (e[5] and e[5] == s[5]):
                    continue
                gs, os_ = given_occ(s[4])
                if not compatible(ge, gs):
                    continue
                full = len(ge) > 1 and ge == gs
                occ = bool(oe) and oe == os_
                rare = surname_n[(sk, e[1])] <= RARE
                if (full and occ) or (full and rare) or (occ and rare):
                    pts = 2 * full + 2 * occ + rare
                    cand[e[0]].append((pts, s, e))
                    back_of[s[0]].append((pts, e[0]))
    for eid, cs in cand.items():
        cs.sort(key=lambda x: -x[0])
        if len(cs) > 1 and cs[1][0] == cs[0][0]:
            continue                               # zwei gleich gute Anfänge: offen
        pts, s, e = cs[0]
        rivals = sorted(back_of[s[0]], key=lambda x: -x[0])
        if len(rivals) > 1 and rivals[1][0] == rivals[0][0]:
            continue
        p1, p2 = e[6], s[6]
        d = km(cen[p1[0]], cen[p2[0]]) if p1[0] in cen and p2[0] in cen else None
        if same_rest(e[4], s[4]):
            tier = "zuweisungsfehler"
        elif (d is not None and d < NEAR_KM) or same_today(p1[0], p2[0]):
            tier = "nachbarort"
        else:
            tier = "sicher" if pts >= 4 else "wahrscheinlich"
        g = gender(e[4])
        per_year[s[1]][tier] += 1
        per_year[s[1]]["beobachtbar"] += 1
        moves.append({"reihe": f"{e[0]}>{s[0]}", "von_id": e[2], "nach_id": s[2], "jahr_von": e[1], "jahr_nach": s[1],
                      "name": e[3], "von": p1[1], "nach": p2[1], "kanton_von": p1[2], "kanton_nach": p2[2],
                      "km": round(d, 1) if d is not None else "", "stufe": tier, "beleg": f"anschluss:{pts}",
                      "geschlecht": g, "zeile_von": e[4], "zeile_nach": s[4]})
        trans["beobachtbar"] += 1
        obs_sex[g or "?"] += 1
        obs_title[bool(TITLE.search(e[4]))] += 1
        if tier in COUNTED:
            mov_sex[g or "?"] += 1
            mov_title[bool(TITLE.search(e[4]))] += 1
            person_moved += 1

    counted = [m for m in moves if m["stufe"] in COUNTED]
    rate = {y: {"beobachtbar": c["beobachtbar"], "umzuege": c["sicher"] + c["wahrscheinlich"],
                "rate_promille": round(1000 * (c["sicher"] + c["wahrscheinlich"]) / c["beobachtbar"], 1) if c["beobachtbar"] else None,
                **{t: c[t] for t in ("sicher", "wahrscheinlich", "nachbarort", "hin_und_zurueck", "zuweisungsfehler")}}
            for y, c in sorted(per_year.items())}
    periods = {}
    for name, a, b in PERIODS:
        o = sum(per_year[y]["beobachtbar"] for y in range(a, b + 1))
        u = sum(per_year[y]["sicher"] + per_year[y]["wahrscheinlich"] for y in range(a, b + 1))
        if o:
            periods[name] = {"beobachtbar": o, "umzuege": u, "rate_promille": round(1000 * u / o, 1)}
    dists = [m["km"] for m in counted if m["km"] != ""]
    bins = {f"{a}–{b} km" if b < 1000 else f"über {a} km": sum(a <= d < b for d in dists) for a, b in KM_BINS}
    flows = Counter((m["von"], m["nach"]) for m in counted)
    gain, loss = Counter(m["nach"] for m in counted), Counter(m["von"] for m in counted)
    net = {t: gain[t] - loss[t] for t in set(gain) | set(loss)}
    canton_flows = Counter((m["kanton_von"], m["kanton_nach"]) for m in counted if m["kanton_von"] != m["kanton_nach"])

    def share(c: Counter, k) -> float | None:
        t = sum(c.values())
        return round(100 * c[k] / t, 1) if t else None

    out = {
        "stand": STAND,
        "regeln": {"seen_share": SEEN_SHARE, "near_km": NEAR_KM, "return_years": RETURN_YEARS,
                   "gezaehlt": list(COUNTED), "orte": "Gemeinde 1914, Konfidenz hoch oder mittel (ptt_orte_b.py)"},
        "uebergaenge": {"beobachtbar": trans["beobachtbar"], **unobservable},
        "personen": {"mit_beobachtbarem_uebergang": person_obs, "mit_umzug": person_moved,
                     "anteil_prozent": round(100 * person_moved / person_obs, 1) if person_obs else None},
        "stufen": dict(Counter(m["stufe"] for m in moves)),
        "je_jahr": rate,
        "perioden": periods,
        "distanz": {"median_km": round(statistics.median(dists), 1) if dists else None, "klassen": bins,
                    "ohne_koordinaten": sum(m["km"] == "" for m in counted)},
        "kantonswechsel_prozent": round(100 * sum(m["kanton_von"] != m["kanton_nach"] for m in counted) / len(counted), 1) if counted else None,
        "frauen_prozent": {"beobachtbar": share(obs_sex, "f"), "umzuege": share(mov_sex, "f")},
        "dr_prof_prozent": {"beobachtbar": share(obs_title, True), "umzuege": share(mov_title, True)},
        "stroeme": [[a, b, n] for (a, b), n in flows.most_common(30)],
        "kantonsstroeme": [[a, b, n] for (a, b), n in canton_flows.most_common(20)],
        "gewinn": sorted(([t, n] for t, n in net.items() if n > 0), key=lambda x: -x[1])[:20],
        "verlust": sorted(([t, n] for t, n in net.items() if n < 0), key=lambda x: x[1])[:20],
    }
    with open(CACHE / f"ptt_migration_{q}.json", "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    if q == "vlm":
        # 1938–1950 erreicht die Schwelle (Textstichprobe 5.12.2026: 34 von 40 plausibel); veröffentlicht werden die
        # Zahlen und die Wechsel ohne Zuweisungsfehler
        out["stichprobe"] = STICHPROBE_VLM
        # Nur Zahlen: Die Lizenz der Daten nach 1914 ist offen (docs/migration_1950.md, Entscheid 2); die Liste mit Namen
        # bleibt bis dahin in .cache/migration_vlm.csv.gz
        with open(NORM / "ptt_migration_vlm_1938_1950.json", "w") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
    with gzip.open(CACHE / f"migration_{q}.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(sorted(moves, key=lambda m: (m["jahr_nach"], m["von"], m["name"])))
    print(json.dumps({k: out[k] for k in ("uebergaenge", "personen", "stufen", "perioden", "distanz", "kantonswechsel_prozent",
                                          "frauen_prozent", "dr_prof_prozent")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
