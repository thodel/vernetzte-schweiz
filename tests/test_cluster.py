import random
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from cluster import MAX_GAP, PAIR_SCORE, PERSON_SCORE, Clusters, block_edges, cluster_group, distinct, edge, firm_name_key, line_key, person_edges, street, woman  # noqa: E402
from link_ptt_ab import forename_tokens  # noqa: E402


def rec(id_, year, fn="", phone="", st="", no="", ak="", widow=False, succ=False, firm=False, fnk="",
        slot=None, line="", full="", occ=(), same_as=""):
    return {"id": id_, "source": "ptt", "year": year, "fn": tuple(forename_tokens(fn)), "phone": phone,
            "st": street(st), "no": no, "ak": ak, "widow": widow, "succ": succ, "firm": firm, "fnk": fnk,
            "slot": slot or ("ptt", str(year)), "line": line, "full": full, "occ": frozenset(occ), "same_as": same_as}


class KeyTest(unittest.TestCase):
    def test_firm_forms_kept(self):
        self.assertEqual(firm_name_key("Gebr. Sulzer"), firm_name_key("Sulzer Gebrüder"))
        self.assertNotEqual(firm_name_key("Preiswerk Söhne"), firm_name_key("Preiswerk & Co."))
        self.assertEqual(firm_name_key("Frey & Co."), firm_name_key("Frey & Cie."))

    def test_street_abbreviations(self):
        self.assertEqual(street("Schanzeng."), street("Schanzengasse"))
        self.assertEqual(street("Wildeggstr."), street("Wildeggstrasse"))
        self.assertEqual(street("Münsterpl."), street("Münsterplatz"))
        self.assertNotEqual(street("Kirchberg"), street("Kirchbergasse"))

    def test_line_key(self):
        self.assertEqual(line_key("Orelli,", "Frau Prof."), line_key("Orelli", "Frau Prof"))


class EdgeTest(unittest.TestCase):
    def test_phone_and_forename(self):
        self.assertIsNotNone(edge(rec("a", 1905, "Hans", "1767"), rec("b", 1907, "Hans", "1767")))

    def test_phone_alone_only_close(self):
        self.assertIsNotNone(edge(rec("a", 1911, phone="14"), rec("b", 1913, phone="14")))
        self.assertIsNone(edge(rec("a", 1905, phone="14"), rec("b", 1909, phone="14")))

    def test_contradictions(self):
        self.assertIsNone(edge(rec("a", 1905, "Alfred", "12"), rec("b", 1906, "Adolf", "12")))
        self.assertIsNone(edge(rec("a", 1905, "S.", "46"), rec("b", 1906, "", "46", widow=True)))
        self.assertIsNone(edge(rec("a", 1898, "G.", "1609"), rec("b", 1900, "G.", "1609", succ=True)))
        self.assertIsNone(edge(rec("a", 1905, "Otto", "1", ak="frei"), rec("b", 1906, "Otto", "1", ak="muler")))

    def test_identical_line_without_number(self):
        a = rec("a", 1902, "J.", full="stegmann j wirt weierboden", line="stegmann j")
        b = rec("b", 1904, "J.", full="stegmann j wirt weierboden", line="stegmann j")
        self.assertIsNotNone(edge(a, b))
        self.assertIsNone(edge(a, {**b, "year": 1909}))


class CityPairTest(unittest.TestCase):
    """Paare der Stadt (Baden 1900 ↔ 1910) verbinden über MAX_GAP hinaus, heben aber keinen Widerspruch auf."""

    def groups(self, a, b):
        recs = [{**r, "source": "ab", "slot": ("ab", str(r["year"])), "sys": "", "bld": frozenset()} for r in (a, b)]
        self.assertEqual(block_edges([0, 1], recs), [])  # zehn Jahre: ohne Paar keine Kante
        found, _ = cluster_group([[0, 1]], recs, [(PAIR_SCORE["wahrscheinlich"], 0, 1, "stadt:beruf")], Counter())
        return len(found)

    def test_ten_years(self):
        self.assertEqual(self.groups(rec("a", 1900, "Paul", occ=("ingen",)), rec("b", 1910, "Paul", ak="diemer", occ=("ingen",))), 1)

    def test_contradiction_stays(self):
        self.assertEqual(self.groups(rec("a", 1900, "Gottlieb", occ=("schne",)),
                                     rec("b", 1910, "Gottlieb", widow=True, occ=("schne",))), 2)
        self.assertEqual(self.groups(rec("a", 1900, "Otto", ak="frei", occ=("wirt",)),
                                     rec("b", 1910, "Otto", ak="muler", occ=("wirt",))), 2)


class BlockTest(unittest.TestCase):
    def test_same_edges_as_all_pairs(self):
        """Der Vorfilter (shared_keys) darf keine Kante verlieren: gleich viel wie der Vergleich aller Paare."""
        rnd = random.Random(1914)
        found = 0
        for firm in (False, True):
            for n in range(60):
                recs = []
                for k in range(40):
                    source, year = rnd.choice(("ptt", "ab")), rnd.randint(1890, 1902)
                    r = rec(f"{n}-{k}", year, rnd.choice(("", "J.", "Johann", "Hans", "Karl", "K.")),
                            rnd.choice(("", "12", "14")) if source == "ptt" else "", rnd.choice(("", "Kirchgasse", "Markt")),
                            rnd.choice(("", "1", "2")), rnd.choice(("", "", "frei")), firm=firm,
                            fnk=rnd.choice(("muler", "&co muler")) if firm else "", slot=(source, str(year)),
                            line=rnd.choice(("", "muler j")), full=rnd.choice(("", "muler j wirt")),
                            occ=rnd.choice(((), ("wirt",), ("schre", "wirt"))))
                    recs.append({**r, "source": source, "sys": "", "bld": frozenset()})
                order = sorted(range(len(recs)), key=lambda i: recs[i]["year"])
                every = [(i, j, edge(recs[i], recs[j])) for x, i in enumerate(order) for j in order[x + 1:]
                         if recs[j]["year"] - recs[i]["year"] <= MAX_GAP and recs[i]["source"] == recs[j]["source"]]
                every = sorted((e[0], i, j, e[1]) for i, j, e in every if e)
                self.assertEqual(sorted(block_edges(list(range(len(recs))), recs)), every)
                found += len(every)
        self.assertGreater(found, 5000)


class ConflictTest(unittest.TestCase):
    def test_initial_does_not_chain_two_forenames(self):
        recs = [rec("a", 1900, "Johann", "5"), rec("b", 1901, "J.", "5"), rec("c", 1902, "Jakob", "5")]
        cl = Clusters(recs)
        self.assertEqual(cl.union(0, 1), "")
        self.assertEqual(cl.union(1, 2), "vorname")

    def test_two_checked_persons(self):
        # Franz und Rudolf von Tavel, Brüder im selben Haus; «R.» im Telefonbuch passt zu beiden
        recs = [{**rec("a", 1893, "R. Franz", st="Schosshaldenstr.", no="22"), "person": "029071"},
                {**rec("b", 1893, "Rud.", st="Schosshaldenstr.", no="22"), "person": "012345"},
                rec("c", 1898, "R.", st="Schosshaldenstr.", no="22")]
        cl = Clusters(recs)
        self.assertEqual(cl.union(0, 2), "")
        self.assertEqual(cl.union(1, 2), "person")

    def test_checked_person_first(self):
        # Franz heisst in den Bänden -Haartman und -Ouchtomsky, Rudolf -Stettler; «Rud. (-Stettler)» gehört zu Rudolf
        def p(id_, year, fn, ak, hls, no="22"):
            return {**line(id_, fn, "Schosshaldenstr.", no, ak=ak, year=year), "person": hls, "muni": "Bern"}
        recs = [p("a1", 1893, "R. Franz", "", "029071"), p("a2", 1903, "Franz", "vhaartman", "029071"),
                p("a3", 1904, "Franz", "ouchtomski", "029071", "1"), p("b1", 1893, "Rud.", "", "012345"),
                p("b2", 1903, "Rud.", "stetler", "012345"), p("c", 1900, "Rud.", "stetler", "")]
        extra = person_edges(recs, lambda r, f: r[f]) + [(8, 5, 0, "m2:sicher"), (8, 5, 3, "m2:sicher")]
        self.assertEqual({e[0] for e in extra}, {PERSON_SCORE, 8})
        found, _ = cluster_group([list(range(6))], recs, extra, Counter())
        self.assertEqual(sorted(sorted(g) for g in found), [[0, 1, 2], [3, 4, 5]])

    def test_two_concurrent_subscribers(self):
        # Vater und Sohn «J.» mit eigener Nummer und Adresse in derselben Ausgabe
        a = rec("a", 1905, "J.", "12", "Kohlenberg", "11")
        b = rec("b", 1905, "J.", "40", "Spalenberg", "3")
        self.assertTrue(distinct(a, b))
        self.assertFalse(distinct(a, {**b, "same_as": "a"}))  # «Derselbe (Wohnung)»
        self.assertFalse(distinct(a, rec("c", 1905, "J.", "12", "Kohlenberg", "11")))


def line(id_, fn, st="", no="", occ=(), ak="", kind="einwohner", year=1900):
    return {**rec(id_, year, fn, st=st, no=no, occ=occ, ak=ak, slot=("ab", str(year))), "source": "ab", "kind": kind,
            "sys": "", "bld": frozenset()}


class TwoLinesTest(unittest.TestCase):
    def test_namesakes_in_one_list(self):
        # Baden 1900: drei Joseph Keller ohne Hausnummer
        a = line("a", "Joseph", "Kappelerhof", occ=("bahnw",))
        for b in (line("b", "Joseph", "Thalackerstrasse", occ=("maler",)), line("c", "Josef", "Zürcherstrasse", occ=("weinh",)),
                  line("d", "Joseph"), line("e", "Joseph", "Kappelerhof", occ=("maler",))):
            self.assertIsNone(edge(a, b))
            self.assertTrue(distinct(a, b))
        # mit Hausnummer dasselbe: Zürich 1897, Apotheker und Zimmerer
        self.assertTrue(distinct(line("a", "Friedr.", "Bleicherweg", "1", ("apoth",)), line("b", "Friedr.", "Albisstr.", "90", ("zimme",))))

    def test_same_person_twice(self):
        a = line("a", "Gustav", "Bahnhofstrasse", "831", ("samen",), "ernst")
        self.assertFalse(distinct(a, line("b", "Gustav", "Zollikon", "", ("samen",), "ernst")))  # Geschäft und Wohnung
        self.assertIsNotNone(edge(line("a", "Leopold", "Halde", occ=("schne",)), line("b", "Leopold", "Mittlere Halde", occ=("schne",))))

    def test_two_persons_in_one_house(self):
        # Aarau 1899, Basel 1908, Bern 1912, Basel 1880: Nachbarzeilen derselben Adresse
        def pair(x, y):
            return line("a", *x[:1], "Rain", "880", *x[1:]), {**line("b", *y[:1], "Rain", "880", *y[1:])}
        for x, y in ((("Jakob", ("tapez",)), ("Joh. Jakob", ("schri",))),
                     (("Emil", ("commi",)), ("Emil", ("cemen",), "schoettli")),
                     (("Ulr.", ("lehre",)), ("Ulr.", ("chauf",))),
                     (("Jules", ("cafet",)), ("Jules", ("cafet",), "ramp"))):
            a, b = pair(x, y)
            self.assertIsNone(edge(a, b))
            self.assertTrue(distinct(a, b))
        a, b = pair(("Ernst", ("agent",), "madoerin"), ("", ("hebam",), "madoerin"))
        self.assertFalse(distinct(a, b))
        self.assertTrue(distinct(a, {**b, "woman": True}))  # «-Madörin Frau, Hebamme»
        # dieselbe Zeile doppelt, oder ein Eintrag ohne Beruf
        self.assertIsNotNone(edge(*pair(("Konr.", ("magaz",)), ("Konrad", ("magaz",)))))
        self.assertIsNotNone(edge(*pair(("Konr.", ("magaz",)), ("Konrad",))))

    def test_woman_in_name_part(self):
        self.assertTrue(woman("— -Madörin Frau, Hebamme, 14 Barfüsserg."))
        self.assertTrue(woman("— Martha, Frl., Lehrerin, Luisenstrasse 20"))
        self.assertFalse(woman("— Schreiber Leop., 16 Ochsenz. (Frau: Trödlerin.)"))

    def test_other_list_without_number(self):
        a = line("a", "Franz Joseph")
        self.assertIsNotNone(edge(a, line("b", "Franz Jos.", kind="berufe")))
        self.assertIsNone(edge(a, line("b", "Joseph Alois", kind="berufe")))
        recs = [line("a", "Joseph"), line("b", "Josef", "Markt"), line("c", "Joseph", kind="berufe")]
        self.assertEqual(block_edges([0, 1, 2], recs), [])  # zwei Namensvettern: offen, wer gemeint ist
        self.assertEqual(len(block_edges([0, 2], recs)), 1)

    def test_offices_in_villages(self):
        self.assertIsNotNone(edge(line("a", "Constant", occ=("insti",), kind="gemeinden"), line("b", "Constant", occ=("telep",), kind="gemeinden")))

    def test_one_list_names_each_person_once(self):
        # Bezirk Aarau 1913, Küttigen: vier «— Rudolf» unter den Landwirten, unterschieden durch den Zunamen
        def g(id_, fn, occupation):
            return {**line(f"aarau:{id_}", fn, occ=("landw",), kind="gemeinden"), "occupation": occupation}
        a, b = g("a", "Rudolf", "Landwirte; Bannwart"), g("b", "Rudolf", "Landwirte; Krusen")
        self.assertIsNone(edge(a, b))
        self.assertTrue(distinct(a, b))
        self.assertTrue(distinct(g("c", "Hans Rud.", "Landwirte; Strichen"), g("d", "Joh. Hrch.", "Landwirte")))
        # dieselbe Person unter zwei Ämtern bleibt eine
        self.assertIsNotNone(edge(g("e", "Jakob", "Gemeindeschreiber; Notar"), g("f", "Jakob", "Notare")))
        # «Zivilstandsbeamter: Wehrli, Rudolf» passt auf vier Rudolf unter den Landwirten: keine Kante
        recs = [g("z", "Rudolf", "Zivilstandsbeamter; alt Ammann"), g("l1", "Rudolf", "Landwirte; Bannwart"), g("l2", "Rudolf", "Landwirte; Krusen")]
        self.assertEqual(block_edges([0, 1, 2], recs), [])
        self.assertEqual(len(block_edges([0, 1], recs)), 1)
        # Waadt 1907: dieselbe Person zweimal in derselben Liste
        vd = [{**line(f"lausanne:{i}", "Adolphe", kind="gemeinden"), "occupation": "Syndic"} for i in "ab"]
        self.assertFalse(distinct(*vd))

    def test_more_evidence_first(self):
        recs = [line("a1", "Jakob", "Halden", "271", ("postp",), year=1896), line("a2", "Jakob", "Halden", "241", ("armen",), year=1896),
                line("b", "Jakob", "Halden", "241", ("armen",), year=1899)]
        found, _ = cluster_group([[0, 1, 2]], recs, [], Counter())
        self.assertIn([1, 2], [sorted(g) for g in found])


if __name__ == "__main__":
    unittest.main()
