"""M3, Teil 1: Einträge derselben Person oder Firma über die Jahre bündeln.

    python scripts/cluster.py

Ein **Eintrag** ist eine Zeile eines Telefonbuch-Jahrgangs oder eines Adressbuch-Bandes.
Eine **Einheit** (Person oder Firma) ist die Menge der Einträge, die sie meinen. Gebündelt
wird je Gemeinde 1914 und Namensschlüssel (Personen: Familienname, Firmen: Leitname);
Personen und Firmen bleiben getrennt.

Kanten (Belege, dass zwei Einträge dieselbe Einheit meinen):
- **Telefonbuch ↔ Telefonbuch**, höchstens 5 Jahre Abstand: gleiche Telefonnummer, Vorname,
  Adresse, Beruf (Regeln in `edge`).
- **Adressbuch ↔ Adressbuch** desselben Bandes (Einwohner-, Berufs-, Gebäudeverzeichnis)
  und benachbarter Bände: dieselben Regeln ohne Telefonnummer.
- **Telefonbuch ↔ Adressbuch**: die Paare aus M2 (`links/ptt_ab/`) der Stufen `sicher`
  und `wahrscheinlich`. `möglich` bleibt ein Paar und bündelt nicht.
- **Paare der Stadt** (`data/norm/ab_pairs.csv`, sources.toml: `pairs`): dieselbe Person in Bänden, die weiter als fünf
  Jahre auseinanderliegen (Baden 1900 und 1910), im Repo der Stadt bestimmt und durchgesehen.
- **Geprüfte Personen** (`data/norm/ab_authority.csv`, «bestätigt»): Einträge derselben Gemeinde, die am HLS-Artikel als
  dieselbe Person bestätigt sind. Sie gehen allen anderen vor, auch über verschiedene Allianznamen und Schreibweisen hinweg.

Die Kanten werden nach Stärke und Zahl der Belege verarbeitet. Zwei Bündel werden nur vereinigt, wenn nichts
widerspricht (`conflict`): zwei am HLS-Artikel geprüfte verschiedene Personen, zwei unvereinbare Vornamen, verschiedene Allianznamen, Witwe und
Nicht-Witwe, oder zwei gleichzeitige Einträge, die nicht dieselbe Einheit sein können
(Vater und Sohn im selben Jahrgang; zwei Zeilen derselben Einwohnerliste, `two_lines`). So verkettet «J.» nicht Johann und Jakob.

Ausgabe:
- links/entities.csv.gz — je Eintrag die Einheit (record_id → entity_id)
- links/entity_edges.csv.gz — die Kanten, die zur Bündelung führten, mit Belegen
- data/norm/entities.csv.gz — je Einheit Name, Ort, Jahre, Nummern, Adressen
- data/norm/cluster_stats.json
"""

from __future__ import annotations

import gc
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import NORM, config, iter_csv, open_csv, write_csv  # noqa: E402
from link_ptt_ab import (  # noqa: E402
    LINKS, NAME_PARTICLES, WIDOW, compare_forenames, drop_quarter, firm_key, forename_tokens, house, initial, nkey,
    load_renumbering, num, numbering, prepare_ptt, skey, stems, token_match,
)
from parse_ptt import FIRM  # noqa: E402

PHONE_GAP = 3        # gleiche Nummer allein verbindet nur über so viele Jahre
PAIR_SCORE = {"sicher": 8, "wahrscheinlich": 5}  # Paare der Stadt, gewichtet wie die Paare aus M2
PERSON_SCORE = 10   # am HLS-Artikel bestätigt: dieselbe Person, vor allen anderen Kanten
MAX_GAP = 5          # Jahre zwischen zwei direkt verbundenen Einträgen
# Bindewörter fallen weg; Rechtsformen bleiben, vereinheitlicht: «Preiswerk Söhne» und
# «Preiswerk & Co.» sind zwei Firmen
FIRM_FILLER = {"und", "u", "et", "e", "firma", "vorm", "vormals"}
FIRM_FORM = {
    "co": "&co", "cie": "&co", "comp": "&co", "ci": "&co", "cia": "&co", "compagnie": "&co",
    "ag": "ag", "sa": "ag", "aktiengesellschaft": "ag", "sohne": "sohne", "soehne": "sohne", "fils": "sohne",
    "gebr": "gebr", "gebrueder": "gebr", "gebruder": "gebr", "freres": "gebr", "frere": "gebr",
    "nachf": "nachf", "nachfolger": "nachf", "succ": "nachf", "successeur": "nachf", "successeurs": "nachf",
    "erben": "erben", "geschw": "geschw",
}
# Nachfolger und Söhne sind eine andere Einheit als der Namensgeber («Winter, G.'s Söhne»)
SUCCESSOR = re.compile(r"\b(Söhne|Sohn|Soehne|Erben|Nachf|Nachfolger|Fils|Successeurs?|Succ)\b", re.I)
# Witwe, auch angehängt («MmeVve»)
WIDOW_ANY = re.compile(r"(Wwe|Witwe|Wittwe|Vve|Veuve)\b|\b(Wb|Ved)\b")
# Frau, Fräulein; gesucht wird nur im Namenteil der Zeile (`woman`)
WOMAN = re.compile(r"\b(Frau|Frl|Frln|Fräul|Fräulein|Mme|Mlle|Madame|dame|Wwe|Witwe|Wittwe|Vve|veuve)\b")
# «Derselbe (Wohnung)»: zweite Nummer des vorangehenden Eintrags
DERSELBE = re.compile(r"^(Derselbe|Dieselbe|Dasselbe|Le même|La même|Idem)\b", re.I)
ENTITY_FIELDS = ["record_id", "entity_id", "source", "year", "municipality"]
EDGE_FIELDS = ["a", "b", "kind", "strength", "evidence"]
SUMMARY_FIELDS = [
    "entity_id", "kind", "municipality", "bfs_today", "canton", "name", "surname", "forename",
    "first_year", "last_year", "years", "n_ptt", "n_ab", "phones", "addresses", "occupations",
]


def firm_name_key(name: str) -> str:
    """Firmenname ohne Rechtsform und Bindewörter, Wörter sortiert («Gebr. Sulzer» = «Sulzer Gebr.»)."""
    words = [nkey(w) for w in re.findall(r"[A-Za-zÀ-ÿ]+", name or "")]
    return " ".join(sorted({FIRM_FORM.get(w, w) for w in words
                            if w and w not in FIRM_FILLER and w not in NAME_PARTICLES}))


def street(raw: str) -> str:
    """Strassenschlüssel wie in M2, dazu abgekürzte Grundwörter ausgeschrieben
    («Schanzeng.» = «Schanzengasse», «Münsterpl.» = «Münsterplatz»)."""
    k = skey(raw)
    if re.search(r"(str|stras)$", k):
        return re.sub(r"(str|stras)$", "strase", k)
    if (raw or "").rstrip().endswith(".") and len(k) > 4:
        for pat, rep in ((r"vorst$", "vorstat"), (r"pl$", "plaz"), (r"w$", "weg"), (r"g$", "gase")):
            if re.search(pat, k):
                return re.sub(pat, rep, k)
    return k


def line_key(*parts: str) -> str:
    """Name und Namenzusatz der Zeile, ohne Satzzeichen («Orelli, Frau Prof.»)."""
    return " ".join(nkey(w) for p in parts for w in re.findall(r"[A-Za-zÀ-ÿ]+", p or "") if nkey(w))


def woman(text: str) -> bool:
    """Steht im Namenteil der Adressbuchzeile «Frau», «Frl.», «dame»? «(Frau: Trödlerin.)» hinter dem Mann zählt nicht."""
    return bool(WOMAN.search(",".join(re.sub(r"\([^)]*\)?", "", text).split(",")[:2])))


# ── Einträge vorbereiten ─────────────────────────────────────────────────

NAME_COLUMNS = ("name1", "name2", "surname", "alliance_name", "forename", "initials", "title", "entity_type")


def resolve_derselbe(rows: list[dict]) -> None:
    """«Derselbe»-Zeilen übernehmen Namen und Art des Eintrags, auf den sie verweisen
    (parent_id, sonst der vorangehende Eintrag derselben Ausgabe); Nummer und Adresse bleiben."""
    by_id = {r["id"]: r for r in rows}
    prev: dict = {}
    for r in sorted(rows, key=lambda r: (r["refcode"], int(r["seq"] or 0))):
        if DERSELBE.match(r["name1"]):
            p = by_id.get(r["parent_id"]) or prev.get(r["refcode"])
            if p is not None:
                for c in NAME_COLUMNS:
                    r[c] = p[c]
                r["_same_as"] = p["id"]
        else:
            prev[r["refcode"]] = r


def ptt_records(cfg: dict) -> Iterator[dict]:
    rows = open_csv(NORM / "ptt_entries.csv.gz")
    resolve_derselbe(rows)
    for r in rows:
        if r["place_confidence"] not in ("hoch", "mittel") or not r["municipality_1914"]:
            continue
        if not prepare_ptt(r):
            continue
        yield {
            "id": r["id"], "source": "ptt", "year": int(r["year"]), "muni": r["municipality_1914"],
            "bfs": r["bfs_today"], "canton": r["canton"], "sk": r["_sk"], "firm": r["_firm"],
            "fn": tuple(r["_fn"]), "ak": r["_ak"],
            "widow": r["_widow"] or bool(WIDOW_ANY.search(" ".join((r["name1"], r["name2"], r["supplement"])))), "st": street(drop_quarter(r["street_name"], r["municipality_1914"])), "no": num(r["_no"]), "bld": r["_bld"], "sys": r["_sys"],
            "line": line_key(r["name1"], r["name2"]),
            "full": line_key(r["name1"], r["name2"], r["supplement"], r["street"]),
            "succ": bool(SUCCESSOR.search(" ".join((r["name1"], r["name2"], r["supplement"])))),
            "occ": frozenset(r["_occ"]), "phone": r["phone_norm"], "fnk": firm_name_key(r["name1"]) if r["_firm"] else "",
            "slot": ("ptt", r["refcode"]),
            "name": (r["name1"] + (", " + r["name2"] if r["name2"] else "")).strip(),
            "surname": r["surname"] or r["name1"], "forename": r["forename"] or r["name2"],
            "occupation": r["occupation"] or r["supplement"],
            "address": r["street"], "same_as": r.get("_same_as", ""), "kind": "", "person": "", "woman": False,
        }


def checked_persons() -> dict[str, str]:
    """Eintrag → HLS-Nummer der Person, für die am HLS-Artikel geprüften Normdaten der Städte. Trägt ein Eintrag zwei
    Personen (Vater und Sohn als Inhaber), ist er als Anker unbrauchbar und fehlt."""
    out = defaultdict(set)
    for a in open_csv(NORM / "ab_authority.csv"):
        if a["hls_id"] and a["hls_check"].startswith("bestätigt"):
            out[a["id"]].add(a["hls_id"])
    return {k: min(v) for k, v in out.items() if len(v) == 1}


def ab_records(cfg: dict) -> Iterator[dict]:
    person = checked_persons()
    labels = {c["id"]: c["label"] for c in cfg["city"]}
    for r in iter_csv(NORM / "ab_entries"):
        firm = r["entry_type"] == "firma" or bool(FIRM.search(f"{r['surname']} {r['forename']}"))
        sk = firm_key(r["surname"]) if firm else nkey(r["surname"])
        if not sk or len(sk) < 2:
            continue
        yield {
            "id": r["id"], "source": "ab", "year": int(r["volume"]), "muni": r.get("municipality") or labels[r["city"]],
            "bfs": "", "canton": "", "sk": sk, "firm": firm,
            "fn": tuple(forename_tokens(r["forename"])) if not firm else (), "ak": nkey(r["alliance_name"]),
            "widow": bool(WIDOW.search(r["text"])), "st": street(drop_quarter(r["street"], r.get("municipality") or labels[r["city"]])), "line": "", "full": "", "succ": bool(SUCCESSOR.search(r["text"])), "no": num(house(r["building_no"])),
            **dict(zip(("sys", "bld"), numbering(r.get("municipality") or labels[r["city"]], r["volume"], house(r["building_no"])))),
            "occ": frozenset(stems(r["occupation"])), "phone": "", "fnk": firm_name_key(r["surname"]) if firm else "",
            "slot": ("ab", r["volume"]), "kind": r["kind"], "person": person.get(r["id"], ""),
            "name": r["text"][:120], "surname": r["surname"], "forename": r["forename"],
            "occupation": r["occupation"], "address": " ".join(x for x in (r["street"], r["building_no"]) if x),
            "same_as": "", "woman": woman(r["text"]),
        }


# ── Kanten ────────────────────────────────────────────────────────────────

def same_house_no(a: dict, b: dict) -> bool:
    """Gleiche Hausnummer; über die Umnummerierung (Aarau 1900) nur über die Konkordanz alt → neu."""
    if a["sys"] != b["sys"]:
        return bool(a["bld"] & b["bld"])
    return bool(a["no"] and a["no"] == b["no"])


def in_order(a: tuple, b: tuple) -> bool:
    """Vornamen Stelle für Stelle vereinbar: «Jos.» und «Jos. Anton» ja, «Franz Joseph» und «Joseph Alois» nein."""
    return bool(a and b) and all(token_match(x, y) for x, y in zip(a, b))


def streets_differ(a: dict, b: dict) -> bool:
    """Zwei verschiedene Strassen; «Halde» und «Mittlere Halde» oder zwei Schreibweisen gelten nicht als verschieden."""
    x, y = a["st"], b["st"]
    return bool(x and y) and x not in y and y not in x and x[:5] != y[:5]


# Gemeindeverzeichnisse, deren Listen jede Person einmal nennen (Bezirk Aarau 1913). In der Waadt 1907 nicht: dort steht
# dieselbe Zeile oft doppelt (Kopfzeile «Syndic, X» und «— X, syndic»; ein Wirt mit zwei Hotels, ein Agent zweier Versicherungen).
LIST_ONCE = ("aarau:",)


def rubric(r: dict) -> str:
    """Liste eines Gemeindeverzeichnisses: das Amt oder Gewerbe vor dem «;» (Bezirk Aarau 1913: «Landwirte; Bannwart»)."""
    return (r.get("occupation") or "").split(";")[0].strip().lower()


def two_lines(a: dict, b: dict) -> bool:
    """Zwei Zeilen der Einwohnerliste desselben Bandes, die zwei Personen meinen. Die Liste nennt jede Person einmal; zwei
    Zeilen mit passendem Vornamen sind Vater und Sohn, Geschwister, Mann und Frau oder Namensvettern. Dieselbe Person
    (Geschäft und Wohnung, doppelt gesetzte Zeile) sind sie nur bei gleichem Allianznamen und gleicher Strasse oder gleichem
    Beruf, oder wenn im selben Haus oder in derselben Strasse Vornamen und Beruf nicht auseinandergehen. In den Listen der
    Gemeinden steht eine Person unter mehreren Ämtern und Gewerben, in derselben Liste aber nur einmal."""
    if a["slot"] == b["slot"] and a.get("kind") == b.get("kind") == "gemeinden" and a["id"].startswith(LIST_ONCE):
        return bool(rubric(a)) and rubric(a) == rubric(b)  # «— Rudolf, Bannwart» und «— Rudolf, Krusen»
    if a["slot"] != b["slot"] or not a.get("kind") == b.get("kind") == "einwohner":
        return False
    occ = bool(a["occ"] & b["occ"])
    street = bool(a["st"] and b["st"]) and not streets_differ(a, b)
    if a["ak"] and a["ak"] == b["ak"]:
        return a.get("woman") != b.get("woman") or not (street or occ)  # «-Blank, G.» und «-Blank, Frau, Hebamme»
    if not street or bool(a["ak"]) != bool(b["ak"]):
        return True  # «Emil, Kommis» und «-Schöttli Emil, Cementarb.» im selben Haus
    if a["fn"] and b["fn"] and (len(a["fn"]) != len(b["fn"]) or not in_order(a["fn"], b["fn"])):
        return True  # «Jakob, Tapezierer» und «Joh. Jakob, Schriftsetzer»
    return not occ and (bool(a["occ"] and b["occ"]) or a.get("woman") != b.get("woman"))


def edge(a: dict, b: dict) -> tuple[int, list[str]] | None:
    """Stärke (höher = früher verarbeitet) und Belege, oder None. Gleiche Gemeinde, gleicher
    Namensschlüssel und gleiche Art (Person/Firma) sind vorausgesetzt."""
    if a["ak"] and b["ak"] and a["ak"] != b["ak"]:
        return None
    if a["widow"] != b["widow"] or a["succ"] != b["succ"]:
        return None
    phone = bool(a["phone"] and a["phone"] == b["phone"])
    street = bool(a["st"] and a["st"] == b["st"])
    number = street and same_house_no(a, b)
    occ = bool(a["occ"] & b["occ"])
    ev = [e for e, ok in (("telefon", phone), ("strasse", street), ("hausnummer", number), ("beruf", occ)) if ok]
    same_slot = a["slot"] == b["slot"]
    if a["firm"]:
        if not same_slot and abs(a["year"] - b["year"]) <= PHONE_GAP and a["full"] and a["full"] == b["full"]:
            return (5, ["ganze-zeile"] + ev)
        named = bool(a["fnk"] and a["fnk"] == b["fnk"])
        if named:
            ev.insert(0, "firmenname")
        if same_slot:
            ok = named and (phone or number)
        else:
            ta, tb = set(a["fnk"].split()), set(b["fnk"].split())
            ok = (named and (phone or street or occ)) or (phone and street and (ta <= tb or tb <= ta)) or \
                 (phone and abs(a["year"] - b["year"]) <= PHONE_GAP)
        return (6 if phone and named else 4 if named else 3, ev) if ok else None
    fn = compare_forenames(list(a["fn"]), list(b["fn"]))
    if fn == "widerspruch":
        return None
    if fn:
        ev.insert(0, f"vorname:{fn}")
    if a["ak"] and a["ak"] == b["ak"]:
        ev.append("allianzname")
    alliance = "allianzname" in ev
    # gleiche Zeile: Name und Namenzusatz (Ämter, «Frau Prof.», nicht erkannte Vornamen),
    # oder die ganze Zeile mit Zusatz und Adresse
    near = abs(a["year"] - b["year"]) <= PHONE_GAP
    full = near and bool(a["full"] and a["full"] == b["full"])
    line = bool(a["line"] and a["line"] == b["line"])
    if full:
        ev.insert(0, "ganze-zeile")
    elif line:
        ev.insert(0, "zeile")
    if same_slot:
        # derselbe Jahrgang/Band: zweite Nummer derselben Person, oder dieselbe Person in
        # Einwohner-, Berufs- und Gebäudeverzeichnis
        if a["source"] == "ab":
            if two_lines(a, b):
                return None
            ok = (fn and (number or (fn != "initiale" and (street or occ or alliance)))) or \
                 (fn in ("gleich", "abkürzung") and not a["no"] and not b["no"] and _unnumbered(a, b, ev))
        else:
            ok = (phone and (fn or alliance or number or not (a["fn"] and b["fn"]))) or \
                 (fn in ("gleich", "abkürzung") and number)
        return (5, ev) if ok else None
    if phone and (fn or alliance or street or line):
        return (7 if fn and fn != "initiale" else 6, ev)
    if full:
        return (5, ev)
    if line and near and (street or not (a["st"] or b["st"])):
        return (4, ev)
    if line and (street or occ):
        return (4, ev)
    if phone and abs(a["year"] - b["year"]) <= PHONE_GAP:
        # gleiche Nummer, gleicher Familienname, kein Widerspruch: die Zeile ist oft verlesen
        return (4, ev)
    if fn in ("gleich", "abkürzung") and (street or occ or alliance):
        return (5 if street else 4, ev)
    if fn == "initiale" and number:
        return (4, ev)
    if fn == "initiale" and street and (occ or alliance):
        return (3, ev)
    if not fn and number and (occ or alliance):
        return (3, ev)
    return None


def _unnumbered(a: dict, b: dict, ev: list[str]) -> bool:
    """Ohne Hausnummer und ohne gemeinsame Strasse, Beruf oder Allianznamen: nur, wenn nichts dagegen spricht. In den
    Listen der Gemeinden (Waadt 1907, Bezirk Aarau 1913) steht eine Person unter mehreren Ämtern und Gewerben, dort darf der Beruf abweichen.
    Ob es im Band Namensvettern gibt, prüft `block_edges`."""
    if not in_order(a["fn"], b["fn"]) or streets_differ(a, b):
        return False
    if a.get("kind") == b.get("kind") != "gemeinden" and a["occ"] and b["occ"]:
        return False
    ev.append("ohne-nummer")
    return True


def distinct(a: dict, b: dict) -> bool:
    """Zwei Einträge desselben Bandes (Telefonbuch: derselben Ausgabe) sind sicher zwei
    Einheiten: Eine Einheit darf mehrfach stehen (zweite Nummer, Geschäft und Wohnung,
    Einwohner- und Berufsverzeichnis), aber nicht als Vater und Sohn mit eigener Nummer.
    Getrennt sind sie, wenn weder Nummer noch Adresse noch ein ausgeschriebener Vorname sie
    verbindet."""
    if a["same_as"] == b["id"] or b["same_as"] == a["id"]:
        return False
    if a["firm"]:
        return bool(a["fnk"] and b["fnk"] and a["fnk"] != b["fnk"])
    if (a["ak"] and b["ak"] and a["ak"] != b["ak"]) or a["widow"] != b["widow"] or a["succ"] != b["succ"]:
        return True
    fn = compare_forenames(list(a["fn"]), list(b["fn"]))
    if fn == "widerspruch" or two_lines(a, b):
        return True
    if fn in ("gleich", "abkürzung") or (a["phone"] and a["phone"] == b["phone"]):
        return False
    same_house = a["st"] and a["st"] == b["st"] and (same_house_no(a, b) or not (a["no"] and b["no"]))
    return not same_house


# ── Bündeln mit Widerspruchsprüfung ────────────────────────────────────────

class Clusters:
    """Union-Find; je Bündel ein Steckbrief (Witwe, Nachfolger, Allianznamen, Vornamen,
    Einträge je Band), damit die Widerspruchsprüfung nicht alle Einträge neu liest."""

    def __init__(self, recs: list[dict]):
        self.recs = recs
        self.parent = list(range(len(recs)))
        self.members = {i: [i] for i in range(len(recs))}
        self.info = {}
        for i, r in enumerate(recs):
            self.info[i] = {"widow": r["widow"], "succ": r["succ"], "aks": {r["ak"]} - {""},
                            "fns": {r["fn"]} - {()}, "slots": {r["slot"]: [r]},
                            "person": r.get("person", "")}

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def conflict(self, ra: int, rb: int, checked: bool = False) -> str:
        """`checked`: am HLS-Artikel bestätigt. Dann zählen Allianzname (zweite Ehe, Schreibweise) und zwei Adressen im
        selben Band (Geschäft und Wohnung) nicht als Widerspruch."""
        A, B = self.info[ra], self.info[rb]
        if A["person"] and B["person"] and A["person"] != B["person"]:
            return "person"
        if A["widow"] != B["widow"]:
            return "witwe"
        if A["succ"] != B["succ"]:
            return "nachfolger"
        if not checked and A["aks"] and B["aks"] and not A["aks"] & B["aks"]:
            return "allianzname"
        for x in A["fns"]:
            for y in B["fns"]:
                if _contradicts(x, y):
                    return "vorname"
        if checked:
            return ""
        small, big = (A, B) if len(A["slots"]) <= len(B["slots"]) else (B, A)
        for slot, ys in small["slots"].items():
            for x in big["slots"].get(slot, ()):
                for y in ys:
                    if distinct(x, y):
                        return "gleichzeitig"
        return ""

    def union(self, i: int, j: int, checked: bool = False) -> str:
        ri, rj = self.find(i), self.find(j)
        if ri == rj:
            return "schon"
        why = self.conflict(ri, rj, checked)
        if why:
            return why
        if len(self.members[ri]) < len(self.members[rj]):
            ri, rj = rj, ri
        self.parent[rj] = ri
        self.members[ri] += self.members.pop(rj)
        A, B = self.info[ri], self.info.pop(rj)
        A["person"] = A["person"] or B["person"]
        A["widow"] |= B["widow"]
        A["succ"] |= B["succ"]
        A["aks"] |= B["aks"]
        A["fns"] |= B["fns"]
        for slot, ys in B["slots"].items():
            A["slots"].setdefault(slot, []).extend(ys)
        return ""


@lru_cache(maxsize=None)
def _contradicts(x: tuple, y: tuple) -> bool:
    return compare_forenames(list(x), list(y)) == "widerspruch"


def shared_keys(r: dict) -> list[tuple]:
    """Merkmale, von denen zwei Einträge verschiedener Bände mindestens eines teilen müssen, damit `edge` einen Beleg
    findet. Ein Vorname allein genügt dort nie. Wer `edge` ändert, muss diese Liste mitführen (tests/test_cluster.py)."""
    return [(f, r[f]) for f in ("phone", "st", "ak", "line", "full") if r[f]] + [("occ", o) for o in r["occ"]]


def namesakes(a: dict, b: dict, block: list[int], recs: list[dict]) -> bool:
    """Passt zu einem der beiden Einträge mehr als eine Zeile der Einwohnerliste des Bandes (im Bezirk Aarau 1913: der Liste
    des anderen Eintrags)? Dann ist offen, wer gemeint ist."""
    if a.get("kind") == b.get("kind") == "gemeinden" and a["id"].startswith(LIST_ONCE):
        # «Zivilstandsbeamter: Wehrli, Rudolf» und vier «— Rudolf» unter den Landwirten: offen, welcher gemeint ist
        lists = [recs[i] for i in block if recs[i]["slot"] == a["slot"] and recs[i].get("kind") == "gemeinden"]
        return any(sum(rubric(r) == rubric(y) and in_order(x["fn"], r["fn"]) for r in lists) > 1 for x, y in ((a, b), (b, a)))
    if a.get("kind") == b.get("kind"):
        return False
    slot = [recs[i] for i in block if recs[i]["slot"] == a["slot"] and recs[i].get("kind") == "einwohner"]
    return any(sum(in_order(x["fn"], r["fn"]) for r in slot) > 1 for x in (a, b))


def block_edges(block: list[int], recs: list[dict]) -> list[tuple[int, int, int, list[str]]]:
    """Kanten eines Namensblocks. Innerhalb eines Bandes wird jedes Paar geprüft, zwischen Bänden nur, wer ein Merkmal
    teilt: bei «Meier» in Zürich (41 850 Einträge) sonst 230 Millionen Paare."""
    out = []
    block = sorted(block, key=lambda i: recs[i]["year"])
    by_key, by_slot = defaultdict(list), defaultdict(list)  # → Stellen im Block; hinten die mit dem nächsten Jahr
    for x in range(len(block) - 1, -1, -1):
        i = block[x]
        a = recs[i]
        mates = by_slot[a["slot"]]
        near = set(mates)
        keys = [(a["source"], *k) for k in shared_keys(a)]  # Telefonbuch ↔ Adressbuch kommt aus M2
        for k in keys:
            for y in reversed(by_key[k]):
                if recs[block[y]]["year"] - a["year"] > MAX_GAP:
                    break
                near.add(y)
        for y in near:
            j = block[y]
            e = edge(a, recs[j])
            if e and not (("ohne-nummer" in e[1] or a.get("kind") == recs[j].get("kind") == "gemeinden")
                          and namesakes(a, recs[j], block, recs)):
                out.append((e[0], i, j, e[1]))
        mates.append(x)
        for k in keys:
            by_key[k].append(x)
    return out


def entity_id(ids: list[str]) -> str:
    return "e" + hashlib.sha1(min(ids).encode()).hexdigest()[:10]


def summarise(eid: str, rs: list[dict]) -> dict:
    rs = sorted(rs, key=lambda r: (r["year"], r["source"]))
    ptt = [r for r in rs if r["source"] == "ptt"]

    def common(field: str, pool: list[dict]) -> str:
        c = Counter(r[field].strip() for r in pool if r[field].strip())
        return c.most_common(1)[0][0] if c else ""
    forenames = Counter(r["forename"].strip() for r in rs if r["forename"].strip())
    full = [f for f in forenames if not re.search(r"\b\w{1,2}\.", f)]
    forename = max(full, key=lambda f: (forenames[f], len(f))) if full else common("forename", rs)
    years = sorted({r["year"] for r in rs})
    return {
        "entity_id": eid, "kind": "firma" if rs[0]["firm"] else "person", "municipality": rs[0]["muni"],
        "bfs_today": common("bfs", rs), "canton": common("canton", rs),
        "name": common("name", ptt or rs) if rs[0]["firm"] else "",
        "surname": common("surname", ptt or rs), "forename": forename if not rs[0]["firm"] else "",
        "first_year": years[0], "last_year": years[-1], "years": " ".join(map(str, years)),
        "n_ptt": len(ptt), "n_ab": len(rs) - len(ptt),
        "phones": " ".join(sorted({r["phone"] for r in ptt if r["phone"]}, key=lambda p: (len(p), p))),
        "addresses": " | ".join(dict.fromkeys(r["address"] for r in reversed(rs) if r["address"]))[:300],
        "occupations": " | ".join(dict.fromkeys(r["occupation"] for r in rs if r["occupation"]))[:200],
    }


# Ein Eintrag im Speicher: Tupel in dieser Reihenfolge. Als Dict (so wollen ihn edge, distinct, summarise) gibt es ihn
# nur, solange seine Gruppe gebündelt wird; 4 Millionen Dicts passten nicht mehr in 24 GB (12.12.2026).
FIELDS = ("id", "source", "year", "muni", "bfs", "canton", "sk", "firm", "fn", "ak", "widow", "st", "no", "bld", "sys",
          "line", "full", "succ", "occ", "phone", "fnk", "slot", "name", "surname", "forename", "occupation", "address",
          "same_as", "kind", "person", "woman")
ID, SOURCE, YEAR, MUNI, SK, FIRM_, SAME_AS = (FIELDS.index(f) for f in
                                              ("id", "source", "year", "muni", "sk", "firm", "same_as"))
COL = {f: k for k, f in enumerate(FIELDS)}
UNIQUE = {"id", "line", "full", "same_as"}  # fast jeder Wert einmalig, zusammenlegen lohnt nicht
EDGE_OUTCOMES = ("vereinigt", "witwe", "gleichzeitig", "nachfolger", "allianzname", "schon", "vorname", "person")


def load_records(cfg: dict) -> list[tuple]:
    """Alle Einträge als Tupel; gleiche Werte (Namen, Strassen, Berufe …) teilen sich ein Objekt."""
    pool: dict = {}
    share = [f not in UNIQUE for f in FIELDS]
    out = []
    for records in (ptt_records(cfg), ab_records(cfg)):
        for r in records:
            if not r["firm"]:
                r["name"] = ""  # braucht nur der Steckbrief der Firmen
            out.append(tuple(pool.setdefault(v, v) if ok and isinstance(v, (str, tuple, frozenset)) else v
                             for v, ok in zip((r[f] for f in FIELDS), share)))
    return out


def block_groups(n: int, links: list[tuple[int, int]]) -> list[int]:
    """Je Block die Nummer seiner Gruppe: Blöcke, zwischen denen ein Beleg steht, gehören zusammen."""
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in links:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    return [find(i) for i in range(n)]


def evidence_count(ev: str | list[str]) -> int:
    """Zahl der Belege: Bei gleicher Stärke geht «Vorname, Strasse, Hausnummer, Beruf» vor «Vorname, Strasse», damit kein
    Namensvetter den Platz der richtigen Zeile einnimmt."""
    return ev.count("+") + 1 if isinstance(ev, str) else len(ev)


def person_edges(recs: list, get) -> list[tuple[int, int, int, str]]:
    """Kanten zwischen den Einträgen derselben geprüften Person in derselben Gemeinde: jeder mit dem ersten und mit dem
    vorangehenden, damit ein Widerspruch (Vorname, Witwe) nur den einen Eintrag abtrennt. `get(r, Feld)` liest ein Feld."""
    by = defaultdict(list)
    for i, r in enumerate(recs):
        if get(r, "person"):
            by[(get(r, "muni"), get(r, "firm"), get(r, "person"))].append(i)
    out = []
    for (_, _, hls), idx in by.items():
        idx.sort(key=lambda i: get(recs[i], "id"))
        for k in range(1, len(idx)):
            out += [(PERSON_SCORE, idx[j], idx[k], f"person:HLS {hls}") for j in sorted({0, k - 1})]
    return out


def cluster_group(blocks: list[list[int]], recs: list[dict], extra: list[tuple[int, int, int, str]],
                  outcome: Counter) -> tuple[list[list[int]], list[tuple]]:
    """Bündelt eine Gruppe von Blöcken für sich → (Bündel, angenommene Kanten). Über die Gruppe hinaus führt keine
    Kante; das Ergebnis ist dasselbe, als würden alle Kanten des Bestands auf einmal nach Stärke verarbeitet."""
    edges: list[tuple] = []
    for block in blocks:
        if len(block) > 1:
            edges += block_edges(block, recs)
    edges += extra
    edges.sort(key=lambda e: (-e[0], -evidence_count(e[3]), recs[e[1]]["id"], recs[e[2]]["id"]))
    cl = Clusters(recs)
    kept = []
    for s, i, j, ev in edges:
        why = cl.union(i, j, s == PERSON_SCORE)
        outcome[why or "vereinigt"] += 1
        if not why:
            kept.append((recs[i]["id"], recs[j]["id"], f"{recs[i]['source']}-{recs[j]['source']}", s,
                         ev if isinstance(ev, str) else "+".join(ev)))
    groups = defaultdict(list)
    for i in range(len(recs)):
        groups[cl.find(i)].append(i)
    return list(groups.values()), kept


def main() -> None:
    gc.disable()  # keine Zyklen; die Läufe der Speicherbereinigung über Millionen Objekte kosten nur Zeit
    cfg = config()
    load_renumbering(cfg)
    recs = load_records(cfg)
    print(f"{len(recs)} Einträge gelesen", flush=True)
    blocks: dict[tuple, list[int]] = defaultdict(list)
    for i, r in enumerate(recs):
        blocks[(r[MUNI], r[SK], r[FIRM_])].append(i)
    block_list = list(blocks.values())
    del blocks
    block_of = [0] * len(recs)
    for b, block in enumerate(block_list):
        for i in block:
            block_of[i] = b
    # Belege, die nicht aus einem Block kommen: «Derselbe»-Zeilen und die Paare aus M2
    pos = {r[ID]: i for i, r in enumerate(recs)}
    extra = []
    for i, r in enumerate(recs):
        j = pos.get(r[SAME_AS])
        if j is not None:
            extra.append((9, j, i, "derselbe"))
    anchors = person_edges(recs, lambda r, f: r[COL[f]])
    extra += anchors
    m2, evidence = 0, {}
    for l in iter_csv(LINKS / "ptt_ab"):
        if l["tier"] in ("sicher", "wahrscheinlich") and "firma-person" not in l["evidence"]:
            i, j = pos.get(l["ptt_id"]), pos.get(l["ab_id"])
            if i is not None and j is not None and recs[i][FIRM_] == recs[j][FIRM_]:
                ev = f"m2:{l['tier']}+{l['evidence']}"
                extra.append((8 if l["tier"] == "sicher" else 5, i, j, evidence.setdefault(ev, ev)))
                m2 += 1
    city_pairs = 0
    for p in open_csv(NORM / "ab_pairs.csv"):
        i, j = pos[p["id_a"]], pos[p["id_b"]]
        if recs[i][FIRM_] == recs[j][FIRM_]:
            extra.append((PAIR_SCORE[p["tier"]], i, j, evidence.setdefault(ev := f"stadt:{p['evidence']}", ev)))
            city_pairs += 1
    del pos
    group_of = block_groups(len(block_list), [(block_of[i], block_of[j]) for _, i, j, _ in extra])
    group_blocks, group_extra = defaultdict(list), defaultdict(list)
    for b, g in enumerate(group_of):
        group_blocks[g].append(b)
    for e in extra:
        group_extra[group_of[block_of[e[1]]]].append(e)
    del extra, block_of, group_of  # `anchors` bleibt, für die Statistik
    print(f"{len(block_list)} Namensblöcke in {len(group_blocks)} Gruppen", flush=True)

    outcome, size = Counter(), Counter()
    kept, summaries = [], []
    entity = [""] * len(recs)
    done = 0
    for g, bs in group_blocks.items():
        idxs = sorted(i for b in bs for i in block_list[b])
        local = {i: k for k, i in enumerate(idxs)}
        rows = [dict(zip(FIELDS, recs[i])) for i in idxs]
        found, edges = cluster_group([[local[i] for i in block_list[b]] for b in bs], rows,
                                     [(s, local[i], local[j], ev) for s, i, j, ev in group_extra.pop(g, ())], outcome)
        kept += [(*e[:4], evidence.setdefault(e[4], e[4])) for e in edges]
        for members in found:
            rs = [rows[k] for k in members]
            eid = entity_id([r["id"] for r in rs])
            size[len(rs)] += 1
            summary = summarise(eid, rs)
            summaries.append(tuple(summary[f] for f in SUMMARY_FIELDS))
            for k in members:
                entity[idxs[k]] = eid
        if (done + len(idxs)) // 500_000 > done // 500_000:
            print(f"{done + len(idxs)} Einträge gebündelt", flush=True)
        done += len(idxs)
    order = sorted(range(len(recs)), key=lambda i: recs[i][ID])
    write_csv(LINKS / "entities.csv.gz", ENTITY_FIELDS,
              ({"record_id": recs[i][ID], "entity_id": entity[i], "source": recs[i][SOURCE], "year": recs[i][YEAR],
                "municipality": recs[i][MUNI]} for i in order))
    n_records = len(recs)
    order = recs = entity = None  # Platz für die Ausgabe
    kept.sort(key=lambda e: (e[0], e[1]))
    write_csv(LINKS / "entity_edges.csv.gz", EDGE_FIELDS, (dict(zip(EDGE_FIELDS, e)) for e in kept))
    del kept
    col = {f: k for k, f in enumerate(SUMMARY_FIELDS)}
    summaries.sort(key=lambda t: (t[col["municipality"]], t[col["surname"]], t[col["forename"]], t[col["entity_id"]]))
    write_csv(NORM / "entities.csv.gz", SUMMARY_FIELDS, (dict(zip(SUMMARY_FIELDS, t)) for t in summaries))
    n_ptt, n_ab, first, last, kind = (col[f] for f in ("n_ptt", "n_ab", "first_year", "last_year", "kind"))
    multi = [t for t in summaries if t[n_ptt] + t[n_ab] > 1]
    stats = {
        "records": n_records, "entities": len(summaries), "entities_multi": len(multi),
        "records_in_multi": sum(t[n_ptt] + t[n_ab] for t in multi),
        "with_ptt_and_ab": sum(1 for t in summaries if t[n_ptt] and t[n_ab]),
        "span_10y": sum(1 for t in summaries if t[last] - t[first] >= 10),
        "edges": {k: outcome[k] for k in EDGE_OUTCOMES if outcome[k]}, "m2_edges": m2,
        "city_pairs": city_pairs, "person_edges": len(anchors),
        "by_kind": dict(Counter(t[kind] for t in summaries)),
        "largest": max(size),
    }
    (NORM / "cluster_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
