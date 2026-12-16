"""Adressbuch-Einträge und Normdaten der Städte → data/norm/ab_entries/<Stadt>.csv.gz, ab_authority.csv.

Liest jede Stadt aus `config/sources.toml` am gepinnten Commit (siehe docs/datenvertrag.md).
"""

from __future__ import annotations

import re
from collections import Counter

from common import NORM, config, fetch, in_window, read_csv, write_csv, write_parts
from parse_ptt import FIRM

ENTRY_FIELDS = [
    "id", "city", "volume", "kind", "page", "entry_type",
    "surname", "alliance_name", "maiden_name", "forename", "title", "civil_status",
    "occupation", "origin", "street", "building_no", "building_no_system",
    "phone_flag", "parse_confidence", "text", "municipality", "district",
]
AUTH_FIELDS = [
    "id", "city", "volume", "qid", "label", "birth", "death", "hls_id", "gnd",
    "tier", "hls_check", "evidence", "score",
]
PAIR_FIELDS = ["id_a", "id_b", "tier", "evidence"]
VISIBLE_TIERS = {"wahrscheinlich", "möglich", "sicher"}


def visible(row: dict) -> bool:
    """Sichtbar ist alles bis «möglich»; verworfen oder in der HLS-Prüfung falsch fällt weg, ebenso «möglich» ohne
    Ortsbezug (Beleg «nur Name+Daten»: in der Stichprobe von docs/normdaten_audit.md 9 von 9 falsch)."""
    if row.get("tier", "") not in VISIBLE_TIERS:
        return False
    if row.get("tier") == "möglich" and (row.get("evidence") or "").strip().startswith("nur Name+Daten"):
        return False
    return not (row.get("hls_check") or "").strip().lower().startswith("falsch")


# Wer bei einer Firma arbeitet oder in einer steht, ist eine Person: «Kanzlist beim Wasserwerk», «Funk, Fritz, in Firma
# Brown Boveri & Cie.». Die Repos der Städte zählen solche Zeilen zum Teil als Firma, weil das Firmenwort im Text steht.
IN_FIRM = re.compile(r"(?:\b(?:in|im|i\.)\s?(?:d\.|der)?\s*(?:Firma|Fa\b)|\b(?:bei|beim)\s)")
EMPLOYEE = re.compile(
    r"(?:[A-Za-zäöüé]*-?(?:arbeiter|arb\.|angestellter?|angest\.|beamter|verkäufer(?:in)?)|[CK]ommis|Buchhalter(?:in)?|[CK]assier|"
    r"(?:Bank|Haupt)-?[ck]assier|(?:Maschinen|Werk)meister|Kanzlist(?:in)?|Dire[kc]t(?:or|ord?\.)|Verwalter|Werkführer|Ausläufer|Abwart|Portier|Magaziner|"
    r"Magazinier|Pro[kc]urist|Sekretär(?:in)?|Kontrolleur|Techniker(?:in)?|Ingenieur|Ladentochter|Bahnwärter|Landwirt|Mechaniker|"
    r"Maschinist|Heizer|empl\.|employée?|commis|caissier|comptable|directeur|mécanicien|chauffeur)(?![A-Za-zäöüé])", re.I)
FIRM_NAME = re.compile(r"&|\+|\b(?:Cie|Co|Comp|Gebr|Gebrüder|Geschwister|Söhne|Sohn|Erben|Hoirie|[Ff]rères|Nachf|Nachfolger|Filiale|"
                       r"vorm|A\.-?G|S\.A)\b")


def is_person(r: dict, city: str) -> bool:
    """Als Firma gezählte Zeile, die eine Person meint: Vorname, im Namen kein Firmenwort, und der Beruf nennt eine Stelle oder
    «in Firma». Basler Firmenzeilen nennen den Inhaber («E. Adolf Würth») und bleiben Firmen."""
    text, job = r.get("text") or "", (r.get("occupation_raw") or "").strip()
    name = f"{r.get('surname') or r.get('surname_inherited') or ''} {r.get('forename') or ''}"
    if not re.match(r"[A-ZÄÖÜÉ][a-zäöüéè]+", r.get("forename") or "") or name[0].isdigit() or FIRM.search(name):
        return False
    if city == "basel" and re.search(r"\bE\. ", text):
        return False
    m = IN_FIRM.search(text)
    start = m.start() if m else text.find(job[:12]) if job and EMPLOYEE.match(job) else -1
    return start > 0 and not FIRM_NAME.search(text[:start])


def entry(city: str, kind: str, r: dict, label: str = "", street_field: str = "street_raw") -> dict:
    occupation = (r.get("occupation_raw") or "").strip()
    if not occupation and kind == "berufe":
        occupation = (r.get("heading") or "").strip()
    return {
        "id": f"{city}:{r['entry_id']}",
        "city": city,
        "volume": r["volume"],
        "kind": kind,
        "page": r.get("page", ""),
        "entry_type": "person" if r.get("entry_type") == "firma" and is_person(r, city) else r.get("entry_type", ""),
        "surname": (r.get("surname") or r.get("surname_inherited") or "").strip(),
        "alliance_name": r.get("alliance_name", ""),
        "maiden_name": r.get("maiden_name", ""),
        "forename": r.get("forename", ""),
        "title": r.get("title", ""),
        "civil_status": r.get("civil_status", ""),
        "occupation": occupation,
        "origin": r.get("origin_raw", ""),
        "street": r.get(street_field, ""),  # sources.toml: street = "<Spalte>", sonst street_raw
        "building_no": r.get("building_no", ""),
        "building_no_system": r.get("building_no_system", ""),
        "phone_flag": r.get("phone_flag", ""),
        "parse_confidence": r.get("parse_confidence", ""),
        "text": r.get("text", ""),
        # Gemeinde 1914; ein Band kann mehrere Gemeinden umfassen (Baden 1910: der Bezirk)
        "municipality": (r.get("municipality") or "").strip() if "municipality" in r else label,
        # Gebiet in der Stadt, wie gedruckt; nur wo die Quelle die Spalte hat (Zürich: Kreis bzw. alte Gemeinde)
        "district": (r.get("district") or "").strip(),
    }


def set_year(row: dict, city: dict) -> dict:
    """Band → Jahr, wo die Kennung des Quell-Repos keine Jahreszahl ist (sources.toml: volume_years, z. B. Bern «1893s» → 1894).
    Die Eintragskennung bleibt, wie sie im Quell-Repo steht."""
    year = city.get("volume_years", {}).get(row.get("volume", ""))
    return {**row, "volume": year} if year else row


def officeholders(city: str, rows: list[dict], cfg: dict) -> list[dict]:
    """Amtsträger aus den Behördenverzeichnissen (Basel): ein Eintrag je Kandidat und Band."""
    out = []
    for c in rows:
        if "behoerden" not in c.get("sources", ""):
            continue
        for v in (c.get("office_volumes") or c.get("volumes") or "").split(";"):
            if not in_window(v, cfg):
                continue
            roles = " ".join(c.get("roles", "").split())
            out.append({
                "id": f"{city}:{c['cand_id']}-{v}", "city": city, "volume": v, "kind": "behoerden",
                "entry_type": "person", "surname": c["surname"], "alliance_name": c.get("alliance_name", ""),
                "forename": c.get("forename", ""), "title": c.get("title", ""), "occupation": roles[:200],
                "text": f"{c.get('title', '')} {c.get('forename', '')} {c['surname']} — {roles}".strip(),
                "parse_confidence": "", "municipality": cfg_label(cfg, city),
            })
    return out


def cfg_label(cfg: dict, city: str) -> str:
    return next(c["label"] for c in cfg["city"] if c["id"] == city)


def main() -> None:
    cfg = config()
    entries: dict[str, dict] = {}
    authority: list[dict] = []
    pairs: list[dict] = []
    stats: Counter = Counter()
    for c in cfg["city"]:
        cid, repo, commit = c["id"], c["repo"], c["commit"]
        for f in c["files"]:
            for r in read_csv(fetch(repo, commit, f["path"])):
                r = set_year(r, c)
                if not in_window(r.get("volume", ""), cfg):
                    stats[(cid, "ausserhalb Zeitfenster")] += 1
                    continue
                e = entry(cid, f["kind"], r, c["label"], f.get("street", "street_raw"))
                if not e["municipality"]:
                    stats[(cid, "ohne Gemeinde")] += 1
                    continue
                prev = entries.get(e["id"])
                if prev is None:
                    entries[e["id"]] = e
                    stats[(cid, "einträge")] += 1
                elif e["street"] and e["street"] not in prev["street"].split(" | "):
                    # weitere Adresse desselben Eintrags (address_seq > 1)
                    prev["street"] += " | " + e["street"]
                    prev["building_no"] += " | " + e["building_no"]
        if c.get("officeholders"):
            for e in officeholders(cid, read_csv(fetch(repo, commit, c["officeholders"])), cfg):
                entries.setdefault(e["id"], e)
                stats[(cid, "amtsträger")] += 1
        for r in read_csv(fetch(repo, commit, c["authority"])):
            r = set_year(r, c)
            if not in_window(r.get("volume", ""), cfg):
                continue
            if not visible(r):
                stats[(cid, "normdaten ausgeblendet")] += 1
                continue
            authority.append({**r, "id": f"{cid}:{r['entry_id']}", "city": cid})
            stats[(cid, "normdaten sichtbar")] += 1
        if c.get("pairs"):
            found = [{"id_a": f"{cid}:{r['entry_id']}", "id_b": f"{cid}:{r['other_id']}", "tier": r["tier"],
                      "evidence": r["evidence"]} for r in read_csv(fetch(repo, commit, c["pairs"]))]
            lost = [p for p in found if p["id_a"] not in entries or p["id_b"] not in entries]
            if lost:
                raise SystemExit(f"{cid}: Paare ohne Eintrag: {lost[:3]}")
            pairs += found
            stats[(cid, "paare über Bände")] = len(found)
    missing = [a["id"] for a in authority if a["id"] not in entries]
    write_parts(NORM / "ab_entries", ENTRY_FIELDS, sorted(entries.values(), key=lambda e: e["id"]), "city")
    write_csv(NORM / "ab_pairs.csv", PAIR_FIELDS, sorted(pairs, key=lambda p: (p["id_a"], p["id_b"])))
    write_csv(NORM / "ab_authority.csv", AUTH_FIELDS, sorted(authority, key=lambda a: (a["id"], a["qid"])))
    for k in sorted(stats):
        print(f"{k[0]:8} {k[1]:26} {stats[k]:>7}")
    print(f"Normdaten ohne Eintrag in den gelesenen Dateien: {len(missing)}", missing[:5])


if __name__ == "__main__":
    main()
