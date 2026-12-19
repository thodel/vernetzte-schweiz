"""M10 (experimentell): Wer zieht von einer Gemeinde in eine andere?

    python scripts/migration.py         # Kandidaten suchen → links/migration.csv, data/norm/migration_stats.json
    python scripts/migration.py site    # Daten für die Seite → site/data/wanderungen.json.gz

Die Bündelung (M3) arbeitet je Gemeinde: wer umzieht, wird zu zwei Einheiten. Hier werden
solche Paare gesucht. Eine Einheit A **verschwindet** aus ihrer Gemeinde (letztes Jahr t),
eine Einheit B mit gleichem Familiennamen und verträglichem Vornamen **erscheint** in einer
anderen Gemeinde zum ersten Mal (erstes Jahr t' mit t < t' ≤ t + MAX_GAP).

Belege und Gegenbelege (Regeln in `evidence`, Stufen in `tier`):
- Vorname: ausgeschrieben gleich, oder Abkürzung; nur Initialen genügen nie.
- Beruf: gleicher Wortstamm, sonst derselbe oder ein verwandter Beruf der feinen Liste
  (scripts/occupations_fine.py), sonst gleiche Berufsklasse (scripts/occupations.py);
  verschiedene Berufe gelten als Gegenbeleg (Berufswechsel kommt vor).
- Titel (Dr., Prof., Ing.) auf beiden Seiten.
- Seltenheit des Familiennamens (Personen-Einheiten in der ganzen Schweiz).
- Eindeutigkeit: A hat genau einen solchen Nachfolger und B genau einen Vorgänger.
- Ausgeschlossen: A erscheint am alten Ort später doch wieder (eine verträgliche Einheit
  dort beginnt nach t), oder B stand schon vorher am neuen Ort.
- Ausnahme für am HLS-Artikel bestätigte Personen (`checked_pairs`): Die Reihe der geprüften Einträge
  ersetzt dort Namen, Punkte und Gegenbelege; auch wer zurückkehrt, zählt mit beiden Wegen.

Ob A wirklich verschwand, lässt sich nur sagen, wenn die alte Gemeinde nach t noch einmal
mit ähnlich vielen Einträgen vorliegt (`left_seen`); ob B wirklich neu ist, nur wenn die neue
Gemeinde vor t' schon vorlag (`new_seen`). Die Telefonbücher nennen nur Abonnenten: neu im
Buch heisst oft «neu ein Telefon», nicht «neu zugezogen». Die Ergebnisse sind Kandidaten.
"""

from __future__ import annotations

import gzip
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NORM, ROOT, iter_csv, open_csv, write_csv  # noqa: E402
from link_ptt_ab import RANK, compare_forenames, forename_tokens, nkey, skey, stems  # noqa: E402
from occupations import CLASSES, LABELS, classify  # noqa: E402
from occupations_fine import WEAK, clean, compare, fine  # noqa: E402

LINKS = ROOT / "links"
MAX_GAP = 6          # Jahre zwischen letztem Eintrag am alten und erstem am neuen Ort
SEEN_SHARE = 0.5     # alte/neue Gemeinde gilt als «vorliegend», wenn sie so viele Einträge hat wie …
CHECKED_SCORE = 6    # Punkte für Wege geprüfter Personen: Schwelle der Stufe «stark», nicht ausgezählt
# Geprüfte Personen, deren Zuordnung in einer Stadt am HLS-Artikel nicht stimmt, bis die Stadt sie berichtigt
WRONG_CHECK: set[str] = set()  # HLS-Nummern; leer, seit Zürich 1623dec Hans Müller (029493) berichtigt hat
# Wechsel bestätigter Personen mit längerer Lücke, die am HLS-Artikel als direkter Umzug belegt sind (19.12.2026)
LONG_GAP_REVIEW = ROOT / "data" / "review" / "ortswechsel_lange_luecke.csv"
NEAR_KM = 5          # Nachbarorte: Umzug oder nur andere Ortszuweisung derselben Zeile
WIDOW = re.compile(r"\b(Wwe|Witwe|Wittwe|Wb|Vve|Veuve|Ved|Frau|Fr\.|Mme|Mlle|Frl|Jgfr)\b", re.I)
# Firmen, Ämter und Institutionen, die die Zerlegung (M1) als Person führt: «Boéchat, les fils
# de Paul», «Richteramt, Schloss», «Kloster St. Scholastika», «Eilboten-Institut», «Eredi fu Giovanni».
# Sie ziehen nicht um, sie verlegen den Sitz; das ist eine andere Frage.
NOT_PERSON = re.compile(
    r"\b(fils|söhne|soehne|erben|eredi|héritiers|gebr|gebrüder|frères|freres|fratelli|cie|co|comp)\b|&"
    r"|amt\b|ämter|schloss|château|verwaltung|kanzlei|kloster|couvent|convento|stift\b|institut|istituto|anstalt"
    r"|verein|société|societa|gesellschaft|genossenschaft|spital|hôpital|ospedale|asyl|schule|école|scuola|seminar"
    r"|kirche|église|chiesa|pfarr|paroisse|bank|banque|banca|kasse|caisse|eilboten|bureau|büro|ufficio|direktion|direction"
    r"|gemeinde|commune|comune|municipio|kommission|commission|komitee|comité", re.I)
GEB = re.compile(r"\b(?:geb\.?|geborne|geborene|née)\s+([A-ZÄÖÜÉ][\wäöüéèà-]{2,})")
# Geschlecht aus dem ersten ausgeschriebenen Vornamen, sonst aus der Berufsform («Lehrerin»)
FEMALE_NAMES = set("""maria marie anna anne annette elisa elise elisabeth elisabetha elise lisette louise luise luisa
    bertha berta rosa rosina rosine emma ida lina frieda frida sophie sophia sofia margaritha margaretha margrith
    marguerite katharina katharine catherine catharina verena barbara magdalena madeleine jeanne julie julia lucie
    adele adèle amélie amelie caroline karoline klara clara martha marthe mathilde pauline josephine joséphine josepha
    johanna hanna henriette wilhelmine giuseppina teresa therese thérèse theresia regina albertine alice helene
    hélène hedwig olga emilie émilie emilia fanny eugenie eugénie laure laura cécile cecile cäcilie elvira elsa ella
    irma lydia rosalie susanna susanne suzanne berthe marianne mina minna nina elena angela carolina francesca
    giovanna caterina antonia anita agnes agathe ottilie walburga kreszentia crescentia franziska françoise
    friederike ernestine christine christina kristina dorothea charlotte amalie amalia esther ruth""".split())
MALE_NAMES = set("""johann johannes jean hans jakob jacob jacques josef joseph giuseppe karl carl charles friedrich
    fritz frédéric heinrich henri henry emil emile émile ernst ernest paul louis ludwig luigi otto rudolf rodolphe
    robert albert alfred eduard edouard édouard edmund oskar oscar franz françois francesco august auguste gottfried
    gottlieb walter walther max adolf adolphe arnold hermann wilhelm guillaume georg georges giorgio peter pierre
    pietro anton antoine antonio konrad conrad ulrich christian samuel jules julius alexander alexandre arthur
    benedikt bernhard caspar kaspar daniel david eugen eugène ferdinand gustav gustave hermann jules leo léon
    leopold léopold martin michael michel nikolaus niklaus philipp philippe theodor théodore thomas viktor victor
    werner xaver alois aloys anselm battista giovanni carlo enrico marc marcel maurice""".split())
FEMALE_OCC = re.compile(r"\w{3,}(?:erin|ärin|nerin|lerin|eurin|istin|antin|entin|innen)\b|\bwitwe\b|\bwwe\b|\w{3,}(?:ière|euse)\b", re.I)
SINGLE_WOMAN = re.compile(r"\b(dom|domest|domestique|magd|dienstmagd|dienstmädchen|sommelière|köchin|cuisinière|"
                          r"bonne|femme de chambre|zimmermädchen|kellnerin|ladentochter|verkäuferin|gouvernante|"
                          r"institutrice|lehrerin|näherin|glätterin|repasseuse|tailleuse|couturière)\b", re.I)


def sex(forename: str, occ: str) -> str:
    for w in re.findall(r"[A-Za-zÀ-ÿ]+\.?", forename or ""):
        if w.endswith(".") or len(w) <= 3:
            continue
        w = w.lower()
        if w in FEMALE_NAMES:
            return "f"
        if w in MALE_NAMES:
            return "m"
    first = (occ or "").split("|")[0]
    return "f" if FEMALE_OCC.search(first) or GEB.search(forename or "") else ""


TITLE = re.compile(r"\b(Dr|Prof|Ing|Pfr|Pfarrer|Not|Fürspr|Architekt|Arch)\b\.?", re.I)
FIELDS = ["from_entity", "to_entity", "surname", "forename_from", "forename_to", "from_muni", "to_muni",
          "from_last", "to_first", "gap", "km", "occ_from", "occ_to", "class", "evidence", "score", "tier",
          "left_seen", "new_seen", "n_surname",
          # Normdaten (links/authority.csv) der einen oder beider Seiten, für die andere Seite mitgenommen
          "qid", "label", "hls_id", "gnd", "auth_tier", "auth_side", "hls_candidates"]
TIERS = ("stark", "mittel", "schwach")
NEIGHBOURS = 10      # Zeilen davor und danach im selben Telefonbuch
LINES: dict[str, list[tuple[int, str]]] = defaultdict(list)   # Band → [(Zeile, Eintrag)]
ALLIANCE: dict[str, str] = {}   # Eintrag → Allianzname
MAIDEN: dict[str, str] = {}     # Adressbuch-Eintrag → Geburtsname («geb. Sandmeier», «née Borel»)
CIVIL: dict[str, str] = {}      # Eintrag → «ledig» (Frl., Mlle) oder «verheiratet» (Frau, Mme, geb., Witwe)
SINGLE_MARK = re.compile(r"\b(Frl|Fräulein|Mlle|Mademoiselle|Jgfr|Jungfer|Demoiselle)\b\.?", re.I)
MARRIED_MARK = re.compile(r"\b(Frau|Mme|Madame|Wwe|Witwe|Wittwe|Wb|Vve|Veuve|geb|née|dame)\b\.?", re.I)


def civil_of(text: str) -> str:
    if SINGLE_MARK.search(text):
        return "ledig"
    return "verheiratet" if MARRIED_MARK.search(text) else ""
RAW: dict[str, str] = {}        # Telefonbuch-Eintrag → Zusatz und Strasse, wie gedruckt
OFFICE: set[str] = set()        # Einträge aus Behördenverzeichnissen: ein Amt, kein Wohnort
PLACE: dict[str, str] = {}      # Eintrag → Strasse und Zusatz ohne das erste Glied (meist der Beruf)
MUNI_CANTON: dict[str, str] = {}
AB_TEL: dict[str, str] = {}     # Adressbuch-Eintrag → gedruckte Telefonnummer («T 535», Lausanne)
# Ortsfeste Angaben: gleicher Wortlaut an zwei Orten ist dieselbe Zeile, kein Umzug (Messung 1)
PLACE_BOUND = re.compile(
    r"gasthaus|gasthof|\bz\.|\bzum\b|\bzur\b|hotel|hôtel|albergo|villa|mühle|moulin|molin|\bhof\b|sindaco|syndic"
    r"|präsident|richter|juge|giudice|post|deposito|buraliste|pfarr|curé|café|restaurant|ristorante|wirtschaft|osteria"
    r"|sägerei|scierie|käserei|fromagerie|latteria|ziegelei|klösterli|laghetto|chalet|maison|krämerei|fuhrhalterei", re.I)
# Strassenwörter, die fast jeder Ort hat: im Zusatz kein Beleg für den alten Ort
GENERIC_STREET = re.compile(r"bahnhof|haupt|dorf|kirch|post|gare|eglise|chiesa|stazione|cantonal|landstr|see|lac|lago|markt|platz|place", re.I)


STREET_TYPE = re.compile(
    r"^(r\.|rue|av\.?|avenue|ch\.?|chemin|rte\.?|route|pl\.?|place|bd\.?|boulevard|quai|q\.|ruelle|via|vicolo|piazza)\s+"
    r"(de la |de l'|de l’|des |du |de |d'|d’)?", re.I)


def street_of(addr: str) -> str:
    """Strassenschlüssel einer Adresse ohne Hausnummer, ohne «rue du», «av. de la» usw."""
    s = re.sub(r"[\s,]*\d+\s*[a-zA-Z]?\b.*$", "", addr or "").strip(" ,.")
    s = re.sub(r"(?<=[a-zäöü])str\.?$", "strasse", s)
    return skey(STREET_TYPE.sub("", s)) if len(s) >= 3 else ""


def coords() -> tuple[dict[str, tuple[float, float]], dict[str, Counter]]:
    """Mittelpunkt je Gemeinde 1914 aus den verorteten Telefonbuch-Einträgen (wie M6), und
    die Strassen je Gemeinde (Telefon- und Adressbuch) für die Prüfung der Ortszuweisung."""
    g: dict[str, list] = defaultdict(lambda: [0.0, 0.0, 0])
    streets: dict[str, Counter] = defaultdict(Counter)
    for r in iter_csv(NORM / "ptt_entries.csv.gz"):
        LINES[r["refcode"]].append((int(r["seq"]), r["id"]))
        if r["alliance_name"]:
            ALLIANCE[r["id"]] = r["alliance_name"]
        RAW[r["id"]] = f"{r['supplement']}, {r['street']}"
        if c := civil_of(f"{r['name1']} {r['name2']} {r['supplement']}"):
            CIVIL[r["id"]] = c
        PLACE[r["id"]] = ", ".join([r["street"], *r["supplement"].split(",")[1:]])
        m = r["municipality_1914"]
        if m and r["canton"]:
            MUNI_CANTON.setdefault(m, r["canton"])
        if r["lat"] and m and r["place_confidence"] in ("hoch", "mittel"):
            x = g[m]
            x[0] += float(r["lat"]); x[1] += float(r["lon"]); x[2] += 1
            if r["street_name"]:
                streets[m][street_of(r["street_name"])] += 1
    for r in iter_csv(NORM / "ab_entries"):
        if r["kind"] == "behoerden":
            OFFICE.add(r["id"])
        if r["alliance_name"]:
            ALLIANCE[r["id"]] = r["alliance_name"]
        if c := civil_of(f"{r['civil_status']} {r['forename']}") or ("verheiratet" if r["maiden_name"] else ""):
            CIVIL[r["id"]] = c
        m = r["maiden_name"] or (GEB.search(r["text"]) or [None, ""])[1]
        if m:
            MAIDEN[r["id"]] = m
        tel = re.search(r"\bT\.? ?(\d{1,5})\b", r["text"])
        if tel:
            AB_TEL[r["id"]] = tel.group(1)
        if r["street"] and r["municipality"]:
            streets[r["municipality"]][street_of(r["street"])] += 1
        PLACE[r["id"]] = r["street"]
    return {m: (v[0] / v[2], v[1] / v[2]) for m, v in g.items() if v[2]}, streets


def misplaced(a: dict, b: dict, streets: dict[str, Counter]) -> str:
    """Grund, das Paar für einen Fehler der Ortszuweisung (M1) statt einen Umzug zu halten.

    Wer umzieht, bekommt eine neue Nummer und eine neue Adresse. Steht B an einer Strasse,
    die es am alten Ort gibt und am neuen kaum, oder an derselben Adresse bzw. Nummer wie A,
    ist meist dieselbe Zeile einem anderen Ort zugewiesen worden (Lausanne 1911–1914 unter
    «Genève», M1). Ein Gasthaus mit gleichem Namen ist ortsfest."""
    if (a["phones"] | a["ab_tel"]) & (b["phones"] | b["ab_tel"]):
        return "gleiche_nummer"
    if b["phones"] and max(map(int, b["phones"])) >= 1000 and b.get("to_city", 0) > 15:
        return "stadtnummer_im_dorf"  # «36.86» unter Prez-vers-Siviriez: ein Stadtlauf unter falschem Ort
    if a["addrs"] & b["addrs"]:
        return "gleiche_adresse"
    if old_place_word(a, b):
        return "ortswort_des_alten_eintrags"
    sa, sb = streets.get(a["muni"], Counter()), streets.get(b["muni"], Counter())
    for s in b["streets"]:
        if s and sa[s] >= 3 and sb[s] < sa[s] / 2:
            return "strasse_des_alten_orts"
    for s in b["occ_streets"]:  # «boulanger, r. des Deux-Marchés», «past., Valentin»
        if len(s) >= 5 and not GENERIC_STREET.search(s) and sa[s] >= 20 and sb[s] < sa[s] / 4:
            return "strasse_des_alten_orts_im_zusatz"
    # Strassenangabe in der Sprache des alten Orts: «Via alla Stazione» unter Luzern
    text = b["occ"] + " " + b["addr_text"]
    lang = LANG.get(b["canton"])
    if lang == "de" and LANG.get(a["canton"]) != "de" and re.search(r"\b(via|piazza|vicolo|rue|avenue|chemin|route|r\.|av\.|ch\.)\s", text, re.I):
        return "strasse_in_anderer_sprache"
    if lang in ("fr", "it") and LANG.get(a["canton"]) == "de" and re.search(r"(strasse|str\.|gasse|weg|platz)\b", text, re.I):
        return "strasse_in_anderer_sprache"
    fa, fb = (nkey(re.sub(r"^(Le|La|Les|St\.?|Ste\.?|Saint|Sainte|San|Santa)\s+", "", m))
              for m in (a["muni"], b["muni"]))
    if fa[:2] == fb[:2] and a.get("km", 99) >= NEAR_KM:
        return "ähnlicher_ortsname"  # Charge B: Läufe unter der Überschrift des Nachbarn im Alphabet
    # Gasthaus, Mühle, Villa, Amt: gleicher Wortlaut oder gleiches Eigenwort («Löwenburg», «Ochsen»)
    if PLACE_BOUND.search(a["occ"]) and PLACE_BOUND.search(b["occ"]) and (
            same_wording(a, b) or (a["stems"] & b["stems"]) - GENERIC_STEMS):
        return "ortsfester_betrieb"
    return ""


# Berufe mit Patent oder Wahl, die es an einem Ort nur wenige Male gibt: gleicher Wortlaut an einem
# anderen Ort ist dann eher ein Umzug als dieselbe Zeile (Messung 4: Guetg, Bouvier, Henauer, Barras)
RARE_PROFESSIONS = {"tierarzt", "apotheker", "arzt", "zahnarzt", "notar", "fürsprecher", "pfarrer", "hebamme",
                    "geometer", "architekt", "ingenieur", "photograph", "optiker", "drogist", "förster"}

GENERIC_STEMS = stems("gasthaus gasthof hotel hôtel albergo villa mühle moulin molino sindaco syndic präsident richter "
                      "juge giudice postablage postbureau deposito postale buraliste pfarrer café restaurant ristorante "
                      "wirtschaft osteria sägerei scierie käserei fromagerie latteria ziegelei chalet maison krämerei "
                      "fuhrhalterei handlung metzgerei bäckerei négociant commerce negozio")


LANG = {k: "de" for k in "ZH LU UR SZ OW NW GL ZG SO BS BL SH AR AI SG AG TG".split()}
LANG.update({k: "fr" for k in "GE VD NE JU".split()}, TI="it")


GENERIC_PLACE = re.compile(r"(ober|unter|mittel|neu|alt|hinter|vorder)?(bahnhof|haupt|dorf|kirch|post|gare|eglise|église|chiesa|"
                           r"stazione|cantonale?|land|see|lac|lago|markt|platz|place|feld|berg|matt|bach|halde|rain|egg|wil|hof|"
                           r"gasse|strasse|route|chemin|avenue|quartier|village|bourg)")


def _letters(s: str) -> str:
    return re.sub(r"[^a-zäöüéèêàâçô]", "", s.lower())


def _close(x: str, y: str) -> bool:
    """Gleich bis auf einen Buchstaben («Bertigny» ~ «Burtigny»)."""
    if abs(len(x) - len(y)) > 1:
        return False
    if len(x) == len(y):
        return sum(c != d for c, d in zip(x, y)) <= 1
    s, t = sorted((x, y), key=len)
    return any(t[:i] + t[i + 1:] == s for i in range(len(t)))


def old_place_word(a: dict, b: dict) -> str:
    """Ein Orts- oder Strassenwort des alten Eintrags steht im neuen, oder der neue Ort heisst
    wie die alte Adresse: dieselbe Zeile unter falschem Ort (M1), kein Umzug. Messung 3:
    «Direktor, auf Robersten» unter Brügg, «Bäcker u. Konditor, Oberdorf» unter Oberdorf (SO),
    «voiturier, Unterseen» unter Interlaken, «Liesbergmühle» unter Liesberg."""
    # Wörter nur aus Strasse und Zusatz nach dem ersten Glied: das erste Glied ist meist der Beruf
    words = {_letters(w) for w in re.findall(r"[A-ZÄÖÜÉ][\wäöüéèàç'-]{4,}", a.get("place_text", ""))}
    words = {re.sub(r"(strasse|str|gasse|weg|graben)$", "", w) for w in words}
    bm = _letters(re.sub(r"\s*\(.*$", "", b["muni"]))
    words = {w for w in words if len(w) >= 6}
    btext = _letters(b["occ"] + " " + b["addr_text"])
    for w in {w for w in words if not GENERIC_PLACE.fullmatch(w) and w != bm} | {_letters(re.sub(r"\s*\(.*$", "", a["muni"]))}:
        if len(w) >= 6 and w in btext:
            return w
    for w in words:
        if len(bm) >= 6 and (w == bm or w.startswith(bm) or bm.startswith(w) or _close(w, bm)):
            return w
    return ""


def same_wording(a: dict, b: dict) -> bool:
    """Gleicher Wortlaut der Berufs- bzw. Zusatzangabe (ohne Satzzeichen und Abkürzungspunkte)."""
    x, y = (re.sub(r"[^a-z]", "", (e["occ"].split("|")[0]).lower()) for e in (a, b))
    return len(x) >= 4 and len(y) >= 4 and (x == y or (min(len(x), len(y)) >= 6 and (x in y or y in x)))


def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def coverage() -> tuple[dict[str, dict[int, int]], dict[str, str]]:
    """Einträge je Gemeinde und Jahr (beide Quellen): wann eine Gemeinde «vorliegt»; dazu
    je Eintrag die Einheit."""
    c: dict[str, Counter] = defaultdict(Counter)
    ent: dict[str, str] = {}
    for r in iter_csv(LINKS / "entities.csv.gz"):
        c[r["municipality"]][int(r["year"])] += 1
        ent[r["record_id"]] = r["entity_id"]
    return c, ent


def seen_after(cov: dict[int, int], year: int) -> bool:
    need = SEEN_SHARE * cov.get(year, 0)
    return any(n >= need for y, n in cov.items() if year < y <= year + MAX_GAP)


def seen_before(cov: dict[int, int], year: int) -> bool:
    need = SEEN_SHARE * cov.get(year, 0)
    return any(n >= need for y, n in cov.items() if year - MAX_GAP <= y < year)


def prepare(r: dict) -> dict | None:
    if r["kind"] != "person" or NOT_PERSON.search(r["surname"] + " " + r["forename"]) or WIDOW.search(r["forename"]) or WIDOW.search(r["occupations"][:40]):
        return None
    fn = forename_tokens(r["forename"])
    if not fn or all(len(k) == 1 for k, _ in fn):
        return None  # nur Initialen: kein Beleg für dieselbe Person anderswo
    occ = r["occupations"]
    addrs = [x.strip() for x in r["addresses"].split("|") if x.strip()]
    return {
        "phones": set(r["phones"].split()),
        "addrs": {nkey(x) for x in addrs if re.search(r"[A-Za-z]{3}.*\d", x)},
        "streets": {street_of(x) for x in addrs} - {""},
        "canton": r["canton"], "addr_text": r["addresses"],
        "id": r["entity_id"], "muni": r["municipality"], "sk": nkey(r["surname"]), "surname": r["surname"],
        "forename": r["forename"], "fn": fn, "first": int(r["first_year"]), "last": int(r["last_year"]),
        "occ": occ, "stems": stems(clean(occ)), "cls": classify(occ), "fine": fine(occ),
        "title": {m.lower().rstrip(".") for m in TITLE.findall(r["forename"] + " " + occ)},
        "sex": sex(r["forename"], occ),
    }


def birth_names_differ(a: dict, b: dict) -> bool:
    """Geburtsnamen zweier Frauen widersprechen sich. Bei einer Frau ist der Allianzname der
    Geburtsname («Wächter-Lindenmann»). Ist B als «geb. X» verheiratet, A aber früher als
    Dienstmagd, Köchin, Lehrerin … unter dem eigenen Familiennamen eingetragen, war A ledig und
    hiess von Geburt so: dann ist B eine andere Frau («Streit, Anna, dom.» ≠ «Anna geb. Wyss»)."""
    if "f" not in (a["sex"], b["sex"]):
        return False
    birth = [{x[:5] for x in e["maiden"] | (e["alli"] if e["sex"] == "f" else set())} for e in (a, b)]
    if birth[0] and birth[1]:
        return not (birth[0] & birth[1])
    if birth[1] and not birth[0] and a["sk"][:5] not in birth[1] and SINGLE_WOMAN.search(a["occ"]):
        return True
    return False


def civil_differs(a: dict, b: dict) -> bool:
    """Zivilstand widerspricht der Zeitfolge: Wer früher verheiratet oder verwitwet war, steht
    später nicht als «Frl.» im Buch. Wer früher «Frl. X» war, kann später nicht «geb. Y» heissen."""
    ca, cb = a.get("civil", set()), b.get("civil", set())
    if "verheiratet" in ca and "ledig" in cb and "verheiratet" not in cb:
        return True
    if "ledig" in ca and "verheiratet" not in ca and b.get("maiden") and a["sk"][:5] not in {m[:5] for m in b["maiden"]}:
        return True
    return False


def evidence(a: dict, b: dict) -> tuple[int, list[str]] | None:
    """Punkte und Belege für «A ist B an einem anderen Ort», None bei Widerspruch."""
    f = compare_forenames(a["fn"], b["fn"])
    if RANK.get(f, 0) < 2:
        return None  # Widerspruch, nur Initiale oder kein Vorname
    if a["sex"] and b["sex"] and a["sex"] != b["sex"]:
        return None  # Jos. Anton ≠ Maria Josepha, Joseph ≠ Marie Jos. (Messung 4)
    if birth_names_differ(a, b):
        return None  # Louise Wächter-Lindenmann ≠ Louise geb. Sandmeier (Messung 4)
    if civil_differs(a, b):
        return None  # Witwe geb. Burkhardt ≠ später «Frl. Bertha» (Messung 5)
    if a["alli"] and b["alli"] and not ({x[:5] for x in a["alli"]} & {x[:5] for x in b["alli"]}):
        return None  # verschiedene Allianznamen: «Spörry-Streiff» ≠ «Spœrri-Duport» (Tröndli = Tröndle)
    full_a, full_b = ({k for k, short in e["fn"] if not short} for e in (a, b))
    if len(full_a) >= 2 and len(full_b) >= 2 and not (full_a <= full_b or full_b <= full_a):
        return None  # Karl Friedrich ≠ Karl Johann
    pts, ev = (2, ["vorname:gleich"]) if f == "gleich" else (1, ["vorname:abkürzung"])
    fc = compare(a["fine"], b["fine"])
    if fc == "anders":
        # verschiedene Berufe in der feinen Liste (Metzger ≠ Bäcker, Schuhmacher ≠ Küfer), auch
        # wenn ein Wort gleich ist («Zinngiesserei, Schneiderg.» ≠ «Schneider») oder die Klasse
        pts -= 2; ev.append("beruf:anders")
    elif a["stems"] & b["stems"]:
        # gleicher Wortlaut zählt weniger: meist dieselbe Zeile, nicht derselbe Mensch anderswo
        if same_wording(a, b):
            pts += 1; ev.append("beruf:wortlaut")
        else:
            pts += 2; ev.append("beruf:wort")
    elif fc == "gleich":  # derselbe Beruf anders geschrieben: «Charcuterie» = «Metzger», «Zimmermann» = «Zimmerer»
        if a["fine"] & b["fine"] <= WEAK:
            pts += 1; ev.append("beruf:allgemein")  # Commis, Kaufmann, Privat …
        else:
            pts += 2; ev.append("beruf:gleich")
    elif fc == "verwandt":  # Bäcker ↔ Konditor, Fürsprecher ↔ Richter, Wirt ↔ Hotel
        pts += 1; ev.append("beruf:verwandt")
    elif fc:
        pass
    elif a["cls"] and a["cls"] == b["cls"]:  # eine Seite ohne Beruf in der feinen Liste
        pts += 1; ev.append("beruf:klasse")
    elif a["cls"] and b["cls"]:
        pts -= 2; ev.append("beruf:anders")
    if {x[:5] for x in a["alli"]} & {x[:5] for x in b["alli"]}:
        pts += 1; ev.append("allianzname")
    if a["phones"] and b["phones"] and not (a["phones"] & b["phones"]):
        pts += 1; ev.append("neu:nummer")
    if a["addrs"] and b["addrs"] and not (a["addrs"] & b["addrs"]):
        pts += 1; ev.append("neu:adresse")
    if a["title"] & b["title"]:
        pts += 1; ev.append("titel")
    if "beruf:wortlaut" in ev and a["fine"] & b["fine"] & RARE_PROFESSIONS:
        ev.append("beruf:selten")
    # Normdaten: dieselbe Person in Wikidata/HLS/GND stützt, eine andere widerspricht
    if a.get("qid") and b.get("qid"):
        if a["qid"] != b["qid"]:
            return None
        pts += 2; ev.append("normdaten:gleich")
    elif a.get("hls") and b.get("hls") and a["hls"] != b["hls"]:
        return None
    elif (({a.get("hls")} | a.get("hlsc", set())) & ({b.get("hls")} | b.get("hlsc", set()))) - {"", None}:
        pts += 1; ev.append("hls:gleich")
    return pts, ev


def carried(a: dict, b: dict, auth: dict) -> dict:
    """Normdaten eines Paares: die der Seite, die welche hat (beide gleich, sonst Widerspruch
    und kein Paar). So bekommt die andere Seite die Links zu Wikidata, HLS und GND mit."""
    ra, rb = auth.get(a["id"]), auth.get(b["id"])
    r = ra or rb
    side = "beide" if ra and rb else "von" if ra else "nach" if rb else ""
    cands = sorted((a.get("hlsc", set()) | b.get("hlsc", set())) - {r["hls_id"] if r else ""})
    return {"qid": r["qid"] if r else "", "label": r["label"] if r else "", "hls_id": r["hls_id"] if r else "",
            "gnd": r["gnd"] if r else "", "auth_tier": r["tier"] if r else "", "auth_side": side,
            "hls_candidates": " ".join(cands)}


def tier(pts: int, ev: list[str], n_surname: int) -> str:
    if n_surname <= 10:
        pts += 2
    elif n_surname <= 40:
        pts += 1
    beruf = any(e in ("beruf:wort", "beruf:wortlaut", "beruf:gleich", "beruf:allgemein", "beruf:verwandt", "beruf:klasse", "titel",
                      "allianzname", "normdaten:gleich", "hls:gleich")
                for e in ev)
    moved = "neu:nummer" in ev or "neu:adresse" in ev
    if pts >= 6 and beruf and moved:
        return "stark"
    if "beruf:wortlaut" in ev and not moved and "beruf:selten" not in ev:
        # gleicher Wortlaut ohne neue Nummer oder Adresse: oft dieselbe Zeile unter anderem Ort (Messung 3);
        # nicht bei seltenen Berufen mit Patent (Tierarzt, Apotheker …), die meist wirklich umzogen (Messung 4)
        return "schwach" if pts >= 4 else ""
    if pts >= 4 and beruf:
        return "mittel"
    if pts >= 4 and moved:  # ohne Berufsbeleg nur mit neuer Adresse oder Nummer (Messung 1)
        return "schwach"
    return ""


def checked_moves(stays: dict[int, set[str]], direct: frozenset = frozenset()) -> list[tuple[str, int, str, int, bool]]:
    """Ortswechsel einer bestätigten Person: (alt, letztes Jahr, neu, erstes Jahr, Rückkehr).
    `stays`: Jahr → Gemeinden, in denen sie mit geprüftem Eintrag steht. `Rückkehr` heisst: sie war
    schon früher am neuen oder ist später wieder am alten Ort. Mehr als MAX_GAP Jahre Lücke nur, wenn
    (alt, letztes Jahr, neu, erstes Jahr) in `direct` steht: am HLS-Artikel als direkter Umzug geprüft.

    Ein Jahr an zwei Orten gilt nur als Übergang, wenn sie davor nur am einen und danach nur am
    anderen steht (das alte Buch führt sie noch). Sonst wohnt sie an beiden Orten (Bundesrat mit
    Haus in Basel) oder ein Eintrag ist falsch zugeordnet: ab dort wird nichts mehr gezählt."""
    years = sorted(stays)
    seq: list[tuple[int, str]] = []
    for i, y in enumerate(years):
        if len(stays[y]) == 1:
            seq.append((y, next(iter(stays[y]))))
            continue
        before = stays[years[i - 1]] if i else set()
        after = stays[years[i + 1]] if i + 1 < len(years) else set()
        if len(stays[y]) == 2 and len(before) == len(after) == 1 and before | after == stays[y]:
            seq.append((y, next(iter(after))))
        else:
            break
    out = []
    for i in range(1, len(seq)):
        (t, a), (u, b) = seq[i - 1], seq[i]
        if a != b and (u - t <= MAX_GAP or (a, t, b, u) in direct):
            back = any(m == a for _, m in seq[i + 1:]) or any(m == b for _, m in seq[:i - 1])
            out.append((a, t, b, u, back))
    return out


def checked_pairs(auth: dict, ents: dict[str, dict]) -> list[dict]:
    """Ortswechsel der am HLS-Artikel bestätigten Personen. Es zählen nur Einträge, die selbst
    bestätigt sind: in einer Einheit kann ein Namensvetter stehen (Emil Strub, Ingenieur in Bern ≠
    Commis in Zürich). Adressbuch-Einträge derselben Einheit, die zwischen den beiden geprüften Jahren
    liegen, grenzen den Wechsel ein (Robert Maillart, Zürich schon 1901 statt 1902).
    Behördenverzeichnisse zählen nicht: das Basler von 1862 führt auch den Bundesrat und den
    eidgenössischen Schulrat (Alfred Escher, der nie in Basel wohnte)."""
    ok = {r["id"]: r["hls_id"] for r in open_csv(NORM / "ab_authority.csv")
          if r["hls_id"] and r["hls_check"].startswith("bestätigt") and r["hls_id"] not in WRONG_CHECK
          and r["id"] not in OFFICE}
    direct: dict[str, set] = defaultdict(set)
    if LONG_GAP_REVIEW.exists():
        for r in open_csv(LONG_GAP_REVIEW):
            if r["urteil"] == "direkt":
                direct[r["hls_id"]].add((r["von"], int(r["letztes_jahr"]), r["nach"], int(r["erstes_jahr"])))
    stays: dict[str, dict[int, set]] = defaultdict(lambda: defaultdict(set))
    unit: dict[tuple, str] = {}
    books: dict[str, set] = defaultdict(set)  # Einheit → Jahre im Adressbuch
    for r in iter_csv(LINKS / "entities.csv.gz"):
        if r["entity_id"] not in ents:
            continue
        y = int(r["year"])
        if not r["record_id"].startswith("ptt:"):
            books[r["entity_id"]].add(y)
        h = ok.get(r["record_id"])
        if h and auth.get(r["entity_id"], {}).get("hls_id") == h:
            stays[h][y].add(r["municipality"])
            unit[h, y, r["municipality"]] = r["entity_id"]
    out = []
    for h in sorted(stays):
        for a, t, b, u, back in checked_moves(stays[h], frozenset(direct[h])):
            ea, eb = unit[h, t, a], unit[h, u, b]
            first = min((y for y in books[eb] if t < y < u), default=u)
            last = max((y for y in books[ea] if t < y < first), default=t)
            out.append({"a": ents[ea], "b": ents[eb], "last": last, "first": first, "back": back, "long": u - t > MAX_GAP})
    return out


def find() -> None:
    rows = open_csv(NORM / "entities.csv.gz")
    n_surname = Counter(nkey(r["surname"]) for r in rows if r["kind"] == "person")
    ents = [e for e in map(prepare, rows) if e and e["sk"]]
    by_sk: dict[str, list[dict]] = defaultdict(list)
    for e in ents:
        by_sk[e["sk"]].append(e)
    cov, rec_ent = coverage()
    geo, streets = coords()
    # Zeilen eines Bandes in Folge; je Einheit ihre Telefonbuch-Einträge
    where: dict[str, tuple[str, int]] = {}
    for ref, lines in LINES.items():
        lines.sort()
        for i, (_, rid) in enumerate(lines):
            where[rid] = (ref, i)
    recs_of: dict[str, list[str]] = defaultdict(list)
    for rid, eid in rec_ent.items():
        recs_of[eid].append(rid)
    # Anteil der Einheiten mit vierstelliger Nummer je Gemeinde (Stadt oder Dorf)
    big, has = Counter(), Counter()
    for r in rows:
        if r["phones"]:
            has[r["municipality"]] += 1
            big[r["municipality"]] += any(len(p) >= 4 for p in r["phones"].split())
    # Städte mit vierstelligen Nummern: ihre Netze reichen in die Vororte (Versoix, Renens)
    cities = [m for m in has if has[m] >= 200 and big[m] / has[m] >= 0.5 and m in geo]
    for e in ents:
        rids = recs_of.get(e["id"], [])
        e["alli"] = {nkey(ALLIANCE[x]) for x in rids if x in ALLIANCE} - {""}
        e["maiden"] = {nkey(MAIDEN[x]) for x in rids if x in MAIDEN} - {""}
        e["civil"] = {CIVIL[x] for x in rids if x in CIVIL}
        if e["maiden"] and not e["sex"]:
            e["sex"] = "f"
        e["ab_tel"] = {AB_TEL[x] for x in rids if x in AB_TEL}
        e["city_numbers"] = big[e["muni"]] / has[e["muni"]] if has[e["muni"]] else 0
        e["canton"] = e["canton"] or MUNI_CANTON.get(e["muni"], "")
        raw = " | ".join(RAW[x] for x in rids if x in RAW)
        e["place_text"] = " | ".join([e["addr_text"], *(PLACE[x] for x in rids if x in PLACE)])
        e["addr_text"] += " | " + raw
        e["occ_streets"] = {street_of(x) for x in re.split(r"[;,|]", e["occ"] + " | " + raw)} - {""}

    # Normdaten: geprüfte Zuordnung (links/authority.csv) und HLS-Kandidaten aus M9
    auth = {r["entity_id"]: r for r in open_csv(LINKS / "authority.csv")}
    hlsc: dict[str, set] = defaultdict(set)
    if (NORM / "hls_candidates.csv.gz").exists():
        for r in open_csv(NORM / "hls_candidates.csv.gz"):
            if r["tier"] in ("wahrscheinlich", "möglich"):
                hlsc[r["entity_id"]].add(r["hls_id"])
    for e in ents:
        a = auth.get(e["id"])
        e["qid"], e["hls"], e["gnd"] = (a["qid"], a["hls_id"], a["gnd"]) if a else ("", "", "")
        e["hlsc"] = hlsc.get(e["id"], set())

    cand: list[tuple[dict, dict, int, list[str]]] = []
    blocked_back = blocked_before = 0
    for sk, es in by_sk.items():
        if len(es) < 2:
            continue
        # Vorname-Initiale als Unterblock (verträgliche Vornamen haben dieselbe)
        sub: dict[str, list[dict]] = defaultdict(list)
        for e in es:
            for k, _ in e["fn"]:
                sub[k[:1].replace("k", "c").replace("j", "i")].append(e)
        pairs, block = set(), []
        for group in sub.values():
            group.sort(key=lambda e: e["first"])
            for a in group:
                for b in group:
                    if a is b or a["muni"] == b["muni"] or not (a["last"] < b["first"] <= a["last"] + MAX_GAP):
                        continue
                    if (a["id"], b["id"]) in pairs:
                        continue
                    pairs.add((a["id"], b["id"]))
                    r = evidence(a, b)
                    if r:
                        block.append((a, b, *r))
        # Gegenbelege: A am alten Ort später wieder, B am neuen Ort schon vorher
        same_place = defaultdict(list)
        for e in es:
            same_place[e["muni"]].append(e)
        for a, b, pts, ev in block:
            if any(x is not a and x["first"] > a["last"] and RANK.get(compare_forenames(a["fn"], x["fn"]), 0) >= 2
                   for x in same_place[a["muni"]]):
                blocked_back += 1
                continue
            if any(x is not b and x["last"] < b["first"] and RANK.get(compare_forenames(b["fn"], x["fn"]), 0) >= 2
                   for x in same_place[b["muni"]]):
                blocked_before += 1
                continue
            cand.append((a, b, pts, ev))

    # Ganze Läufe falsch verortet (M1): Stehen um die erste Zeile von B weitere Einträge, die
    # ebenfalls vom alten Ort A «gekommen» wären, ist der Lauf A zugehörig, nicht B.
    # (Nachbarn mit demselben Familiennamen zählen nicht: Geschwister stehen untereinander.)
    arrivals = defaultdict(dict)  # alter Ort → {Einheit am neuen Ort, die von dort käme: Namensschlüssel}
    for a, b, _, _ in cand:
        arrivals[a["muni"]][b["id"]] = b["sk"]

    def run_from_old_place(a: dict, b: dict) -> int:
        n = 0
        for rid in recs_of.get(b["id"], []):
            if rid not in where:
                continue
            ref, i = where[rid]
            lines = LINES[ref]
            for _, other in lines[max(0, i - NEIGHBOURS): i + NEIGHBOURS + 1]:
                e = rec_ent.get(other)
                if e and e != b["id"] and arrivals[a["muni"]].get(e, b["sk"]) != b["sk"]:
                    n += 1
        return n

    # Eindeutigkeit in beide Richtungen
    outs, ins = Counter(c[0]["id"] for c in cand), Counter(c[1]["id"] for c in cand)
    out_rows, stats, dropped = [], Counter(), []
    stats["kandidaten_vor_eindeutigkeit"] = len(cand)
    # Mehrdeutig, aber klar vorn: höchstens drei Kandidaten je Seite und mindestens 2 Punkte vor jedem
    # anderen Paar, das A oder B enthält (etwa gleicher Beruf gegen andere Berufe)
    by_a: dict[str, list] = defaultdict(list)
    by_b: dict[str, list] = defaultdict(list)
    for c in cand:
        by_a[c[0]["id"]].append(c)
        by_b[c[1]["id"]].append(c)

    def clear_best(c: tuple) -> bool:
        a, b, pts, _ = c
        rivals = [x[2] for x in by_a[a["id"]] + by_b[b["id"]] if x is not c]
        return len(by_a[a["id"]]) <= 3 and len(by_b[b["id"]]) <= 3 and all(pts >= r + 2 for r in rivals)

    for c in cand:
        a, b, pts, ev = c
        if outs[a["id"]] > 1 or ins[b["id"]] > 1:
            if not clear_best(c):
                stats["mehrdeutig"] += 1
                continue
            ev = ev + ["eindeutig:abstand"]
            stats["mehrdeutig_aber_klar"] += 1
        elif not (outs[a["id"]] == 1 and ins[b["id"]] == 1):
            continue
        d = round(km(geo[a["muni"]], geo[b["muni"]]), 1) if a["muni"] in geo and b["muni"] in geo else ""
        to_city = min((km(geo[b["muni"]], geo[c]) for c in cities), default=0) if b["muni"] in geo else 0
        why = misplaced({**a, "km": d if d != "" else 99}, {**b, "to_city": to_city}, streets) or ("nachbarzeilen_vom_alten_ort" if run_from_old_place(a, b) >= 2 else "")
        if why:
            stats["ortszuweisung:" + why] += 1
            dropped.append({"from_entity": a["id"], "to_entity": b["id"], "reason": "ortszuweisung:" + why})
            continue
        n_s = n_surname[a["sk"]]
        t = tier(pts, ev, n_s)
        if not t:
            stats["zu_schwach"] += 1
            dropped.append({"from_entity": a["id"], "to_entity": b["id"], "reason": "zu_schwach:" + "+".join(ev)})
            continue
        left = seen_after(cov[a["muni"]], a["last"])
        new = seen_before(cov[b["muni"]], b["first"])
        cls = a["cls"] if a["cls"] == b["cls"] else (b["cls"] or a["cls"]) if not (a["cls"] and b["cls"]) else ""
        if d != "" and d < NEAR_KM:
            ev = ev + ["nachbarort"]
        out_rows.append({
            "from_entity": a["id"], "to_entity": b["id"], "surname": a["surname"],
            "forename_from": a["forename"], "forename_to": b["forename"],
            "from_muni": a["muni"], "to_muni": b["muni"], "from_last": a["last"], "to_first": b["first"],
            "gap": b["first"] - a["last"], "km": d, "occ_from": a["occ"][:120], "occ_to": b["occ"][:120],
            "class": cls, "evidence": "+".join(ev), "score": pts, "tier": t,
            "left_seen": int(left), "new_seen": int(new), "n_surname": n_s,
            **carried(a, b, auth),
        })
        stats[t] += 1
        stats["beide_vorliegend"] += left and new
        stats["mit_normdaten"] += bool(out_rows[-1]["qid"])
        stats["mit_hls_kandidat"] += bool(out_rows[-1]["hls_candidates"])
    # Geprüfte Personen: Hier steht fest, dass A und B dieselbe sind; Namensvettern, Vornamenform,
    # Rückkehr und Eindeutigkeit zählen nicht. Schon gefundene Paare werden «stark».
    by_id = {r["entity_id"]: r for r in rows if r["entity_id"] in auth}
    listed = {(r["from_entity"], r["to_entity"]): r for r in out_rows}
    found = list(out_rows)
    for w in checked_pairs(auth, by_id):
        a, b, t0, t1 = w["a"], w["b"], w["last"], w["first"]
        ma, mb = a["municipality"], b["municipality"]
        old = listed.get((a["entity_id"], b["entity_id"]))
        if old:
            stats[old["tier"]] -= 1
            stats["stark"] += 1
            stats["geprüft_schon_gefunden"] += 1
            old["evidence"] += "+person:geprüft"
            old["tier"] = "stark"
            continue
        left = seen_after(cov[ma], t0)
        if w["back"] and not left:
            stats["rückkehr_ohne_band"] += 1  # kein Band des alten Orts in der Zwischenzeit: Wegzug nicht belegt
            continue
        if any((r["to_entity"] == b["entity_id"] and r["from_last"] >= t0)
               or (r["from_entity"] == a["entity_id"] and r["to_first"] <= t1) for r in found):
            stats["geprüft_mit_zwischenstation"] += 1  # Wilhelm Bracher: Zürich → Biel → Bern
            continue
        d = round(km(geo[ma], geo[mb]), 1) if ma in geo and mb in geo else ""
        ca, cb = classify(a["occupations"]), classify(b["occupations"])
        new = seen_before(cov[mb], t1)
        out_rows.append({
            "from_entity": a["entity_id"], "to_entity": b["entity_id"], "surname": a["surname"],
            "forename_from": a["forename"], "forename_to": b["forename"], "from_muni": ma, "to_muni": mb,
            "from_last": t0, "to_first": t1, "gap": t1 - t0, "km": d,
            "occ_from": a["occupations"][:120], "occ_to": b["occupations"][:120],
            "class": ca if ca == cb else (cb or ca) if not (ca and cb) else "",
            "evidence": "person:geprüft" + ("+rückkehr" if w["back"] else "") + ("+lücke_geprüft" if w["long"] else "")
                        + ("+nachbarort" if d != "" and d < NEAR_KM else ""),
            "score": CHECKED_SCORE, "tier": "stark",
            "left_seen": int(left), "new_seen": int(new), "n_surname": n_surname[nkey(a["surname"])],
            **carried({"id": a["entity_id"]}, {"id": b["entity_id"]}, auth),
        })
        for k in ("stark", "mit_normdaten", "rückkehr_geprüft" if w["back"] else "wechsel_geprüft"):
            stats[k] += 1
        stats["lange_lücke_geprüft"] += w["long"]
        stats["beide_vorliegend"] += left and new
    out_rows.sort(key=lambda r: (TIERS.index(r["tier"]), r["from_last"], r["surname"]))
    write_csv(LINKS / "migration.csv", FIELDS, out_rows)
    write_csv(NORM / "migration_dropped.csv.gz", ["from_entity", "to_entity", "reason"], dropped)
    stats.update({"personen_einheiten": len(rows), "geprueft": len(ents),
                  "später_am_alten_ort": blocked_back, "vorher_am_neuen_ort": blocked_before})
    (NORM / "migration_stats.json").write_text(json.dumps(dict(stats), ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(dict(stats), ensure_ascii=False))
    # Stempel der Eingaben: scripts/check_migration.py merkt daran neue Gemeinden, Jahrgänge und Regeln
    from check_migration import write_stamp  # noqa: PLC0415
    write_stamp()


def site() -> None:
    """site/data/wanderungen.json.gz für #/wanderungen.

    - `places`: [Name, Kanton, Breite, Länge] (nur Orte, die vorkommen)
    - `classes`: [Schlüssel, Bezeichnung]
    - `moves`: [von, nach (Index in places), letztes Jahr alt, erstes Jahr neu, Klasse (-1 keine),
      Stufe (0 stark, 1 mittel, 2 schwach), km, Name, Beruf alt, Beruf neu, entity alt, entity neu,
      beide Seiten vorliegend (0/1), Normdaten [QID, Bezeichnung, HLS, GND, Stufe, Seite von/nach/beide,
      Elites-suisses-Kennungen] oder 0, HLS-Kandidaten (Liste)]
    """
    rows = open_csv(LINKS / "migration.csv")
    es: dict[str, list] = defaultdict(list)  # Elites suisses je Wikidata-Kennung (scripts/elites_suisses.py)
    if (NORM / "elites_suisses.csv.gz").exists():
        for r in open_csv(NORM / "elites_suisses.csv.gz"):
            es[r["qid"]].append(r["es_id"])
    geo, _ = coords()
    canton = {r["municipality"]: r["canton"] for r in iter_csv(NORM / "entities.csv.gz")}
    names = sorted({m for r in rows for m in (r["from_muni"], r["to_muni"]) if m in geo})
    idx = {m: i for i, m in enumerate(names)}
    ckey = {k: i for i, (k, _, _) in enumerate(CLASSES)}
    moves = []
    for r in rows:
        if r["from_muni"] not in idx or r["to_muni"] not in idx:
            continue
        moves.append([idx[r["from_muni"]], idx[r["to_muni"]], int(r["from_last"]), int(r["to_first"]),
                      ckey.get(r["class"], -1), TIERS.index(r["tier"]), float(r["km"] or 0),
                      f"{r['surname']}, {r['forename_to'] or r['forename_from']}", r["occ_from"][:60], r["occ_to"][:60],
                      r["from_entity"], r["to_entity"], int(r["left_seen"] == "1" and r["new_seen"] == "1"),
                      [r["qid"], r["label"], r["hls_id"], r["gnd"], r["auth_tier"], r["auth_side"], es.get(r["qid"], [])] if r["qid"] else 0,
                      r["hls_candidates"].split()])
    out = {"places": [[m, canton.get(m, ""), round(geo[m][0], 4), round(geo[m][1], 4)] for m in names],
           "classes": [[k, LABELS[k]] for k, _, _ in CLASSES], "moves": moves}
    path = ROOT / "site" / "data" / "wanderungen.json.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{path.relative_to(ROOT)}: {len(moves)} Wanderungen zwischen {len(names)} Gemeinden")


if __name__ == "__main__":
    site() if sys.argv[1:] == ["site"] else find()
