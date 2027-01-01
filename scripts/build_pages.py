"""M4: Daten für Suche, Einheiten-, Adress- und Ortsseiten → site/data/.

    python scripts/build_pages.py

Liest nur Dateien im Repo (data/norm/, links/). Alles wird in Teile zerlegt, damit der
Browser nur lädt, was eine Seite braucht:

Die Teile sind gzip-gepackt (`.json.gz`); der Browser entpackt sie.

- `names/<xx>.json.gz` — Suchindex, nach den ersten zwei Buchstaben des Familien- bzw.
  Firmennamens (ohne Akzente, klein); je Einheit eine kurze Zeile, zuletzt die Quelle
  (t = nur Telefonbuch, a = nur Adressbuch, b = beide).
- `e/<xx>.json.gz` — Einheiten mit allen Einträgen, Normdaten und möglichen weiteren
  Adressbuch-Einträgen; `xx` = Zeichen 2–3 der `entity_id`.
- `a/<xx>.json.gz` — Adressen (Gemeinde, Strasse, Hausnummer) mit den Einträgen aller Jahre;
  `xx` = FNV-1a des Adressschlüssels, letztes Byte hex (gleich gerechnet in app.js).
- `keys.json.gz` — alle Namensschlüssel (scripts/fuzzy.py) mit häufigster Schreibung, Zahl der
  Einheiten und den Teilen des Suchindex, in denen sie stehen (M7); `forenames.json` —
  Sprachformen der Vornamen (Charles = Carl).
- `g/<xx>.json.gz` (FNV des Gemeindenamens) und `places.json` — Gemeinden 1914:
  Einträge je Jahr, häufigste Namen.
"""

from __future__ import annotations

import gzip
import json
import re
import shutil
import sys
import tomllib
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cluster import street  # noqa: E402
from common import NORM, ROOT, iter_csv, open_csv  # noqa: E402
from fuzzy import key_of_label  # noqa: E402
from link_ptt_ab import VARIANTS, house, num  # noqa: E402
from occupations_fine import fine  # noqa: E402

OUT = ROOT / "site" / "data"
SMALL_PLACE = 50  # Gemeinden mit weniger Einheiten zeigt die Suche nur mit Gemeinde ganz (site/assets/pages.js)
KIND_LABEL = {"einwohner": "Einwohner", "berufe": "Berufe", "bewohner": "Gebäude", "behoerden": "Behörden",
              "eigentuemer": "Hauseigentümer", "gemeinden": "Gemeinden (Ämter und Gewerbe)"}


def fold(s: str) -> str:
    """Klein, ohne Akzente, nur Buchstaben a–z (wie fold() in app.js)."""
    s = (s or "").replace("ß", "ss").replace("æ", "ae").replace("œ", "oe").replace("Æ", "ae").replace("Œ", "oe")
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z]", "", "".join(c for c in s if not unicodedata.combining(c)))


def fnv(s: str, mask: int = 0xFF) -> str:
    """FNV-1a 32 über UTF-8, `& mask` als zwei Hex-Zeichen (wie fnv() in pages.js). mask 0xFF =
    256 Teile, 0x3F = 64 Teile (weniger Dateien: der Pages-Deploy bricht bei rund 3 500
    Dateien nach 10 Minuten ab)."""
    h = 0x811C9DC5
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h & mask:02x}"


def src_flag(s: dict) -> str:
    """Quelle einer Einheit: t = nur Telefonbuch, a = nur Adressbuch, b = beide."""
    t, a = int(s["n_ptt"]) > 0, int(s["n_ab"]) > 0
    return "b" if t and a else ("t" if t else "a")


def name_shard(label: str) -> str:
    k = fold(re.sub(r"^(von|v\.|de|du|la|le|van|zum|zur)\s+", "", label.strip(), flags=re.I))
    return (k + "__")[:2] if k else "__"


def addr_key(muni: str, st: str, no: str) -> str:
    return f"{muni}|{st}|{no}"


def dump(path: Path, obj) -> None:
    """JSON; endet der Name auf .gz, gepackt und ohne Zeitstempel (der Browser entpackt mit
    DecompressionStream). GitHub Pages liefert .gz-Dateien unverändert aus."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if path.suffix == ".gz":
        data = gzip.compress(data, mtime=0)
    path.write_bytes(data)


def main() -> None:
    with open(ROOT / "config" / "sources.toml", "rb") as f:
        cfg = tomllib.load(f)
    vol_urls = {c["id"]: c.get("volume_urls", {}) for c in cfg["city"]}
    city_label = {c["id"]: c["label"] for c in cfg["city"]}
    summ = {s["entity_id"]: s for s in iter_csv(NORM / "entities.csv.gz")}
    member = {m["record_id"]: m["entity_id"] for m in iter_csv(ROOT / "links" / "entities.csv.gz")}
    auth = {a["entity_id"]: a for a in open_csv(ROOT / "links" / "authority.csv")}
    # Elites suisses (UNIL): Personenseiten zu einer Wikidata-Kennung (scripts/elites_suisses.py)
    es: dict[str, list] = defaultdict(list)
    if (NORM / "elites_suisses.csv.gz").exists():
        for r in open_csv(NORM / "elites_suisses.csv.gz"):
            es[r["qid"]].append(r["es_id"])
    # Elites suisses über Name und Lebensjahre (scripts/elites_match.py); «schwach» wird nicht gezeigt
    esc: dict[str, list] = defaultdict(list)
    if (NORM / "elites_candidates.csv.gz").exists():
        for r in open_csv(NORM / "elites_candidates.csv.gz"):
            if r["tier"] in ("wahrscheinlich", "möglich"):
                esc[r["entity_id"]].append([r["es_id"], r["es_name"], r["birth"], r["death"], r["tier"], r["why"], r["es_qid"]])

    records: dict[str, list] = defaultdict(list)
    addresses: dict[str, dict] = {}
    place_years: dict[str, Counter] = defaultdict(Counter)
    place_geo: dict[str, list] = defaultdict(lambda: [0.0, 0.0, 0])
    place_meta: dict[str, dict] = {}

    def add_address(muni: str, raw_street: str, st: str, no: str, eid: str, rec: dict) -> str:
        if not (st and no):
            return ""
        k = addr_key(muni, st, no)
        a = addresses.setdefault(k, {"k": k, "m": muni, "names": Counter(), "r": []})
        a["names"][f"{raw_street.strip()} {no}"] += 1
        a["r"].append({"y": rec["y"], "s": rec["s"], "e": eid, "t": rec["t"]})
        return k

    # Telefonbücher
    ptt_by_id = {}
    for r in iter_csv(NORM / "ptt_entries.csv.gz"):
        muni = r["municipality_1914"]
        if muni and r["place_confidence"] in ("hoch", "mittel"):
            place_years[muni][int(r["year"])] += 1
            if r["lat"]:
                g = place_geo[muni]
                g[0] += float(r["lat"])
                g[1] += float(r["lon"])
                g[2] += 1
            place_meta.setdefault(muni, {"canton": r["canton"], "bfs": r["bfs_today"]})
        eid = member.get(r["id"])
        if not eid:
            continue
        ptt_by_id[r["id"]] = r
        text = " | ".join(x for x in (", ".join(y for y in (r["name1"], r["name2"]) if y), r["supplement"]) if x)
        rec = {"id": r["id"], "y": int(r["year"]), "s": "ptt", "t": text, "a": r["street"], "ph": r["phone"],
               "c": f"PTT-Archiv P-260, {r['refcode']}, S. {r['page']}"}
        img = re.search(r"(\d+)$", r["image"] or "")
        if r["batch"] == "A" and img:  # Seitenbild (IIIF des PTT-Archivs); Charge B: Bild-Nr. unbekannt
            rec["u"] = f"https://iiif.ptt-archiv.ch/iiif/3/{r['refcode']}_{int(img.group(1)):04d}.jp2/full/max/0/default.jpg"
        no = num(house(r["house_no"]))
        rec["ak"] = add_address(muni, r["street_name"] or r["street"], street(r["street_name"]), no, eid, rec)
        records[eid].append(rec)

    # Adressbücher
    ab_text = {}  # nur der Text: mit ganzen Zeilen (4,2 Mio. Einträge) reichte der Speicher des Pages-Laufs nicht mehr (12.12.2026)
    for r in iter_csv(NORM / "ab_entries"):
        ab_text[r["id"]] = r["text"]
        eid = member.get(r["id"])
        if not eid:
            continue
        city = r["city"]
        rec = {"id": r["id"], "y": int(r["volume"]), "s": "ab", "t": r["text"],
               "a": " ".join(x for x in (r["street"], r["building_no"]) if x), "ph": "",
               "c": f"Adressbuch {city_label[city]} {r['volume']}" + (f", S. {r['page']}" if r["page"] else "")
                    + f" ({KIND_LABEL.get(r['kind'], r['kind'])})"}
        if vol_urls[city].get(r["volume"]):
            rec["u"] = vol_urls[city][r["volume"]]
        no = num(house(r["building_no"]))
        rec["ak"] = add_address(r["municipality"] or city_label[city], r["street"], street(r["street"]), no, eid, rec)
        records[eid].append(rec)

    # mögliche weitere Adressbuch-Einträge (M2-Paare ausserhalb der Einheit)
    maybe: dict[str, list] = defaultdict(list)
    for l in iter_csv(ROOT / "links" / "ptt_ab"):
        eid = member.get(l["ptt_id"])
        if eid and member.get(l["ab_id"]) != eid and l["ab_id"] in ab_text:
            maybe[eid].append({"id": l["ab_id"], "y": int(l["ab_volume"]), "tier": l["tier"], "t": ab_text[l["ab_id"]]})

    # M9: wahrscheinliche HLS-Einträge aus der umgekehrten Prüfung (docs/hls_abdeckung.md)
    hls_hint: dict[str, list] = defaultdict(list)
    if (NORM / "hls_candidates.csv.gz").exists():
        who = {r["hls_id"]: r for r in open_csv(NORM / "hls_coverage.csv.gz")}
        for c in open_csv(NORM / "hls_candidates.csv.gz"):
            if c["tier"] == "wahrscheinlich" and c["hls_id"] in who:
                w = who[c["hls_id"]]
                hls_hint[c["entity_id"]].append([c["hls_id"], w["name"], int(w["birth"]),
                                                 int(w["death"]) if w["death"] else 0, c["why"]])

    # M10: Wanderungen (links/migration.csv) je Einheit, mit den Normdaten der anderen Seite
    moved: dict[str, list] = defaultdict(list)
    if (ROOT / "links" / "migration.csv").exists():
        for w in open_csv(ROOT / "links" / "migration.csv"):
            au_w = {k: w[k] for k in ("qid", "label", "hls_id", "gnd", "auth_tier", "auth_side")} if w["qid"] else None
            if au_w and es.get(w["qid"]):
                au_w["es"] = es[w["qid"]]
            hc = w["hls_candidates"].split()
            ev_w = w["evidence"].split("+")  # ck: beide Seiten am HLS-Artikel bestätigt; rk: dazu Rückkehr
            rk = {"ck": 1, **({"rk": 1} if "rückkehr" in ev_w else {})} if "person:geprüft" in ev_w else {}
            moved[w["from_entity"]].append({"d": "nach", "e": w["to_entity"], "m": w["to_muni"], "y": int(w["to_first"]),
                                            "t": w["tier"], "au": au_w, "hc": hc, **rk})
            moved[w["to_entity"]].append({"d": "von", "e": w["from_entity"], "m": w["from_muni"], "y": int(w["from_last"]),
                                          "t": w["tier"], "au": au_w, "hc": hc, **rk})

    # M10b: Wege von Frauen über den Zivilstand (links/frauen_wege.csv, Versuch); «schwach» nicht
    zw: dict[str, list] = defaultdict(list)
    if (ROOT / "links" / "frauen_wege.csv").exists():
        for w in open_csv(ROOT / "links" / "frauen_wege.csv"):
            if w["stufe"] == "schwach":
                continue
            for side, other, d in (("von", "nach", "nach"), ("nach", "von", "von")):
                for eid in w[f"{side}_einheiten"].split():
                    zw[eid].append({"d": d, "typ": w["typ"], "t": w["stufe"], "e": w[f"{other}_einheiten"].split()[:1],
                                    "n": w[f"{other}_name"], "m": w[f"{other}_gemeinde"], "y": w[f"{other}_jahre"],
                                    "b": w["belege"]})

    # Unterreiter «Wege von Frauen» (#/wanderungen?v=frauen): alle Paare, kompakt
    if (ROOT / "links" / "frauen_wege.csv").exists():
        types = ["mann→witwe", "verheiratet→witwe", "ledig→verheiratet", "ledig→witwe"]
        dump(OUT / "frauen_wege.json.gz", {"types": types, "pairs": [
            [types.index(w["typ"]), ["wahrscheinlich", "möglich", "schwach"].index(w["stufe"]), w["belege"],
             [w["von_name"], w["von_gemeinde"], w["von_jahre"], (w["von_einheiten"].split() or [""])[0], w["von_text"][:160]],
             [w["nach_name"], w["nach_gemeinde"], w["nach_jahre"], (w["nach_einheiten"].split() or [""])[0], w["nach_text"][:160]]]
            for w in open_csv(ROOT / "links" / "frauen_wege.csv") if w["typ"] in types]})

    # Historisches Grundbuch Basel (EOS): Häuser zu Einträgen in Basel (scripts/eos_link.py)
    eos: dict[str, list] = defaultdict(list)
    if (ROOT / "links" / "eos_haeuser.csv").exists():
        order = {"sicher": 0, "wahrscheinlich": 1, "möglich": 2}
        for w in open_csv(ROOT / "links" / "eos_haeuser.csv"):
            eos[w["entity_id"]].append([w["dossier"], w["hgb_adresse"], w["hgb_jahre"], int(w["hgb_personen"] or 0),
                                        w["stufe"], w["beleg"], w["familie"], w["jahre"], w["adresse"]])
        for v in eos.values():
            v.sort(key=lambda x: (order.get(x[4], 3), -x[3]))

    # Kirchenbücher: Personen zu Einheiten (scripts/kirchenbuecher_link.py)
    kb: dict[str, list] = defaultdict(list)
    if (ROOT / "links" / "kirchenbuecher_personen.csv").exists():
        order = {"sicher": 0, "wahrscheinlich": 1, "möglich": 2}
        for w in open_csv(ROOT / "links" / "kirchenbuecher_personen.csv"):
            kb[w["entity_id"]].append([w["person"], w["name"], w["partner"], w["heirat"], w["stufe"], w["beleg"], w["pfarrei"]])
        for v in kb.values():
            v.sort(key=lambda x: (order.get(x[4], 3), x[1]))

    # Einheiten und Suchindex
    shards: dict[str, dict] = defaultdict(dict)
    names: dict[str, list] = defaultdict(list)
    by_muni: dict[str, list] = defaultdict(list)  # Suchzeilen je Gemeinde, für kleine Gemeinden ganz in g/
    for eid, s in summ.items():
        rs = sorted(records.get(eid, []), key=lambda r: (r["y"], r["s"], r["id"]))
        if not rs:
            continue
        label = s["name"] if s["kind"] == "firma" and s["name"] else ", ".join(x for x in (s["surname"], s["forename"]) if x)
        a = auth.get(eid)
        ent = {"id": eid, "k": s["kind"], "n": label, "m": s["municipality"], "c": s["canton"],
               "y": [int(s["first_year"]), int(s["last_year"])], "ph": s["phones"], "o": s["occupations"], "r": rs}
        if a:
            ent["au"] = {k: a[k] for k in ("qid", "label", "birth", "death", "hls_id", "gnd", "tier", "source",
                                           "evidence", "hls_check")}
            if es.get(a["qid"]):
                ent["au"]["es"] = es[a["qid"]]
        hk = [h for h in hls_hint.get(eid, ()) if not (a and a["hls_id"] == h[0])]
        if hk:
            ent["hk"] = hk
        if moved.get(eid):
            ent["mv"] = moved[eid]
        if esc.get(eid):
            ent["esc"] = esc[eid]
        if eos.get(eid):
            ent["eos"] = eos[eid][:4]
        if kb.get(eid):
            ent["kb"] = kb[eid][:4]
        if zw.get(eid):
            ent["zw"] = zw[eid][:6]
        seen = {r["id"] for r in rs}
        mb = sorted({m["id"]: m for m in maybe.get(eid, []) if m["id"] not in seen}.values(), key=lambda m: (m["y"], m["id"]))
        if mb:
            ent["mb"] = mb[:20]
        shards[eid[1:3]][eid] = ent
        row = names[name_shard(s["surname"] or label)]
        row.append(
            [eid, label, s["municipality"], int(s["first_year"]), int(s["last_year"]), "f" if s["kind"] == "firma" else "p",
             len(rs), (a["tier"][0] if a else ""), s["occupations"][:60], src_flag(s),
             sorted(fine(s["occupations"]))])
        by_muni[s["municipality"]].append(row[-1])

    if OUT.exists():
        for sub in ("e", "a", "g", "names"):
            shutil.rmtree(OUT / sub, ignore_errors=True)
    for k, v in shards.items():
        dump(OUT / "e" / f"{k}.json.gz", v)
    keys: dict[str, dict] = {}
    for k, v in names.items():
        v.sort(key=lambda x: (fold(x[1]), x[2], x[3]))
        dump(OUT / "names" / f"{k}.json.gz", v)
        for row in v:
            fk = key_of_label(row[1], row[5])
            if len(fk) < 2:
                continue
            e = keys.setdefault(fk, {"n": Counter(), "c": 0, "s": set()})
            e["c"] += 1
            e["s"].add(k)
            bare = re.sub(r"^(von|v\.|de|du|la|le|van|zum|zur)\s+", "", row[1].strip(), flags=re.I)
            e["n"][re.split(r"[,-]", bare)[0].strip() if row[5] == "p" else (bare.split() or [""])[0]] += 1
    # M7: Liste aller Namensschlüssel für die unscharfe Suche, und die Sprachformen der Vornamen
    dump(OUT / "keys.json.gz", sorted([fk, e["n"].most_common(1)[0][0], e["c"], sorted(e["s"])] for fk, e in keys.items()))
    dump(OUT / "forenames.json", [line.split() for line in VARIANTS])

    # Adressen
    ashards: dict[str, dict] = defaultdict(dict)
    for k, a in addresses.items():
        a["r"].sort(key=lambda r: (r["y"], r["s"]))
        ashards[fnv(k)][k] = {"m": a["m"], "n": a["names"].most_common(1)[0][0], "r": a["r"]}
    for k, v in ashards.items():
        dump(OUT / "a" / f"{k}.json.gz", v)

    # Gemeinden
    ents_by_place: dict[str, Counter] = defaultdict(Counter)
    surnames: dict[str, Counter] = defaultdict(Counter)
    for s in summ.values():
        ents_by_place[s["municipality"]][s["kind"]] += 1
        if s["kind"] == "person" and s["surname"]:
            surnames[s["municipality"]][s["surname"].strip()] += 1
    places, gshards = [], defaultdict(dict)
    for muni in sorted(set(place_years) | set(ents_by_place), key=fold):
        g = place_geo.get(muni)
        meta = place_meta.get(muni, {})
        geo = [round(g[0] / g[2], 5), round(g[1] / g[2], 5)] if g and g[2] else None
        years = dict(sorted(place_years.get(muni, {}).items()))
        gshards[fnv(muni, 0x3F)][muni] = {
            "n": muni, "c": meta.get("canton", ""), "bfs": meta.get("bfs", ""), "geo": geo, "years": years,
            "ent": dict(ents_by_place.get(muni, {})), "top": surnames[muni].most_common(10),
        }
        if 0 < len(by_muni.get(muni, ())) < SMALL_PLACE:
            # kleine Gemeinde: alle Einheiten (Zeilen wie names/), damit #/suche?m=… sie ohne Namen ganz zeigt
            gshards[fnv(muni, 0x3F)][muni]["all"] = sorted(by_muni[muni], key=lambda x: (fold(x[1]), x[3]))
        places.append([muni, meta.get("canton", ""), sum(years.values())])
    for k, v in gshards.items():
        dump(OUT / "g" / f"{k}.json.gz", v)
    dump(OUT / "places.json", places)
    print(f"site/data: {sum(len(v) for v in shards.values())} Einheiten in {len(shards)} Teilen, "
          f"{len(addresses)} Adressen, {len(places)} Gemeinden, Suchindex {len(names)} Teile")


if __name__ == "__main__":
    main()
