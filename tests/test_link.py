import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from link_ptt_ab import (GENERIC_FIRM, compare_forenames, forename_tokens, nkey, same_house_or_name,  # noqa: E402
                         same_person, skey, tier_for)


def cmp(ptt: str, ab: str) -> str:
    return compare_forenames(forename_tokens(ptt), forename_tokens(ab))


class ForenameTest(unittest.TestCase):
    def test_agree(self):
        for ptt, ab, want in [
            ("Charles", "Carl", "gleich"), ("Gustave", "Gustav", "gleich"), ("Louis", "Ludwig", "gleich"),
            ("Konradin", "Conradin", "gleich"), ("Hch.", "Heinrich", "abkürzung"),
            ("Jos.", "Joseph", "abkürzung"), ("Chs.", "Carl", "abkürzung"), ("Fr.", "Friedr.", "initiale"),
            ("E.", "Hermann Emil", "initiale"), ("J. J.", "Joh. Jak.", "initiale"),
        ]:
            self.assertEqual(cmp(ptt, ab), want, (ptt, ab))

    def test_contradict(self):
        # Fälle aus der Stichprobe, die zuerst falsch verknüpft wurden
        for ptt, ab in [("Ad.", "Andr"), ("Alf.", "Adolf"), ("Ernst", "Erhard u. Jacob"), ("Jules", "Isaac"),
                        ("Aug.", "Anton"), ("August", "Albert"), ("Emil", "Emilie"), ("Alfred", "geb. Wolf, Anna"),
                        ("W.", "Julius. Weinhandlung")]:
            self.assertEqual(cmp(ptt, ab), "widerspruch", (ptt, ab))

    def test_missing(self):
        self.assertEqual(cmp("", "Carl"), "")


class TierTest(unittest.TestCase):
    def test_close_years(self):
        self.assertEqual(tier_for(["vorname:initiale", "strasse"], 1, 3, 4), "sicher")
        self.assertEqual(tier_for(["vorname:gleich"], 1, 3, 4), "wahrscheinlich")
        self.assertEqual(tier_for(["strasse"], 1, 3, 4), "möglich")
        self.assertEqual(tier_for([], 1, 3, 4), "")
        self.assertEqual(tier_for(["vorname:gleich", "strasse"], 2, 3, 4), "")  # zwei Personen

    def test_generation_gap(self):
        self.assertEqual(tier_for(["vorname:initiale", "strasse"], 1, 3, 20), "möglich")
        self.assertEqual(tier_for(["vorname:gleich", "strasse"], 1, 3, 20), "wahrscheinlich")
        self.assertEqual(tier_for(["strasse", "hausnummer"], 1, 3, 20), "")
        self.assertEqual(tier_for(["vorname:gleich", "allianzname"], 1, 3, 35), "")
        self.assertEqual(tier_for(["vorname:gleich", "strasse", "hausnummer"], 1, 3, 35), "möglich")

    def test_firm_against_person(self):
        self.assertEqual(tier_for(["firma-person", "strasse", "beruf"], 1, 3, 5), "möglich")
        self.assertEqual(tier_for(["firma-person", "strasse"], 1, 3, 5), "")
        self.assertEqual(tier_for(["firma-person", "vorname:initiale", "strasse", "hausnummer"], 1, 3, 5),
                         "wahrscheinlich")


class PersonTest(unittest.TestCase):
    def entry(self, fn: str, ak: str = "", no: str = "") -> dict:
        tokens = forename_tokens(fn)
        return {"_fn": tokens, "_ak": nkey(ak), "_no": no, "_group": ("x", nkey(ak), tokens[0][0][:1] if tokens else "")}

    def test_same_person(self):
        self.assertTrue(same_person(self.entry("Otto", no="895"), self.entry("Otto", "Siebenmann", "895")))
        self.assertTrue(same_person(self.entry("Friedr."), self.entry("Friedrich")))
        self.assertFalse(same_person(self.entry("Alfred"), self.entry("Adolf")))
        self.assertFalse(same_person(self.entry("Otto", "Frey"), self.entry("Otto", "Müller")))
        self.assertFalse(same_person(self.entry("Otto", no="12"), self.entry("Otto", no="14")))

    def test_name_key(self):
        self.assertEqual(nkey("Schießer"), nkey("Schiesser"))
        self.assertEqual(nkey("Dreyfuß"), nkey("Dreifus"))
        self.assertEqual(nkey("Jäcker"), nkey("Jaecker"))


if __name__ == "__main__":
    unittest.main()


class BigCityTest(unittest.TestCase):
    """Bern (M5): Namensvettern in der Grossstadt, gemessen in data/review/m5_bern_lausanne.csv."""

    def test_abbreviated_streets(self):
        self.assertEqual(skey("Marktg."), skey("Marktgasse"))
        self.assertEqual(skey("Kramg"), skey("Kramgasse"))
        self.assertEqual(skey("Bärenpl."), skey("Bärenplatz"))
        for name in ("Seidenweg", "Schlossberg", "Hasenburg", "Aarberg"):
            self.assertNotIn("gas", skey(name), name)

    def test_initial_and_phone_sign_not_enough_for_common_names(self):
        ev = ["vorname:initiale", "telefonzeichen"]
        self.assertEqual(tier_for(ev, 1, 2, 0), "wahrscheinlich")
        self.assertEqual(tier_for(ev, 1, 40, 0), "")  # «Müller, R.» in Bern 1900: keine Verknüpfung

    def test_generic_firm_words(self):
        for w in ("Schweizerische", "Café", "Bureau", "Gesellschaft"):
            self.assertIn(nkey(w), GENERIC_FIRM, w)
        self.assertNotIn(nkey("Volksbank"), GENERIC_FIRM)

    def test_attached_entry_needs_house_or_full_name(self):
        def rec(fn, st="", no=""):
            return {"_fn": forename_tokens(fn), "_st": skey(st), "_no": no}
        moser_f = rec("F.", "Wabernstrasse", "22")
        self.assertFalse(same_house_or_name(rec("Frieda", "Predigergasse", "10"), moser_f))
        self.assertTrue(same_house_or_name(rec("Fr.", "Wabernstr.", "22"), moser_f))
        self.assertTrue(same_house_or_name(rec("Theophil", "Kirchg.", "6"), rec("Theophil", "Kramgasse", "7")))
        # Zürich 1900: gleiche Nummer an anderer Strasse; ein Lesefehler in der Strasse zählt nicht
        self.assertFalse(same_house_or_name(rec("", "Sihlstrasse", "6"), rec("", "Röslistrasse", "6")))
        self.assertTrue(same_house_or_name(rec("", "", "6"), rec("", "Röslistrasse", "6")))
        self.assertTrue(same_house_or_name(rec("", "Neuong", "32"), rec("", "Neuengasse", "32")))
        self.assertTrue(same_house_or_name(rec("", "Längg., Gesellschaftsstrasse", "18a"),
                                           rec("", "Gesellschaftsstrasse", "18a")))



class LinkCase:
    """Kleine Adressbuch- und Telefonbuch-Datensätze für link_city."""

    AB_COLS = ("id", "city", "volume", "kind", "page", "entry_type", "surname", "alliance_name", "maiden_name",
               "forename", "title", "civil_status", "occupation", "origin", "street", "building_no",
               "building_no_system", "phone_flag", "parse_confidence", "text", "municipality", "district")
    PTT_COLS = ("id", "year", "name1", "name2", "supplement", "street", "entity_type", "surname", "alliance_name",
                "forename", "initials", "title", "occupation", "street_name", "house_no", "municipality_1914")

    def ab(self, i, surname, forename="", street="", no="", entry_type="person", text=""):
        r = dict.fromkeys(self.AB_COLS, "")
        r.update(id=i, city="basel", volume="1874", surname=surname, forename=forename, street=street,
                 building_no=no, entry_type=entry_type, municipality="Basel", phone_flag="0",
                 text=text or f"{surname} {forename}")
        return r

    def ptt(self, name1, street, no, name2="", entity_type="firma"):
        r = dict.fromkeys(self.PTT_COLS, "")
        r.update(id="ptt:x", year="1883", name1=name1, name2=name2, entity_type=entity_type,
                 street=f"{street} {no}", street_name=street, house_no=no, municipality_1914="Basel")
        return r

    def link(self, ptt, ab):
        from link_ptt_ab import ab_index, link_city, prepare_ptt
        p = prepare_ptt(ptt)
        out, _ = link_city({"id": "basel"}, [p], ab_index(ab), {"Basel": ["1874"]})
        return {r["ab_id"] for r in out}



class BaselSicherTest(LinkCase, unittest.TestCase):
    """Basel 1874, Stichprobe 29.11.2026 (data/review/m2_stichprobe.csv Nr. 302, 311, 319)."""

    def test_firm_words(self):
        from link_ptt_ab import firm_key, firm_words
        f = lambda n: firm_words(n, firm_key(n))  # noqa: E731
        self.assertEqual(f("Basler Feuerversicherungsgesellsch."),
                         f("Basler Versicherungs-Gesellschaft gegen Feuerschaden"))
        self.assertFalse(f("Basler Feuerversicherungsgesellsch.") & f("Basler Lebensversicherungs-Gesellschaft"))

    def test_generic_firm_needs_a_further_word(self):
        ab = [self.ab(f"a{i}", n, street="Elisabethenstr.", no="46", entry_type="firma")
              for i, n in enumerate(("Basler Lebensversicherungs-Gesellschaft",
                                     "Basler Versicherungs-Gesellschaft gegen Feuerschaden",
                                     "Basler Rückversicherungs-Gesellschaft",
                                     "Basler Transportversicherungs-Gesellschaft"))]
        self.assertEqual(self.link(self.ptt("Basler Feuerversicherungsgesellsch.", "Elisabethenstr.", "46"), ab),
                         {"a1"})

    def test_firm_does_not_pull_in_a_person_at_the_same_house(self):
        ab = [self.ab("firm", "Iselin u. Comp.", street="Rittergasse", no="22", entry_type="firma"),
              self.ab("caro", "Iselin", "Carolina", street="Ritterg.", no="22", text="— Carolina, Rent., 22 Ritterg.")]
        self.assertEqual(self.link(self.ptt("Iselin & Cie.", "Rittergasse", "22"), ab), {"firm"})

    def test_firm_and_person_with_forenames_stay_together(self):
        ab = [self.ab("pers", "Püschel", "A.", street="Centralstr.", no="117"),
              self.ab("firm", "Püschel", "A.", street="Centralstr.", no="117", entry_type="firma")]
        p = self.ptt("Püschel", "Centralstr.", "117", name2="A.", entity_type="person")
        p["surname"], p["forename"] = "Püschel", "A."
        self.assertEqual(self.link(p, ab), {"pers", "firm"})

    def test_firm_and_person_without_forenames_stay_together(self):
        ab = [self.ab("pers", "Siebenmann", street="Oberthor", no="226"),
              self.ab("firm", "Siebenmann Gebr.", street="Oberthor", no="226", entry_type="firma")]
        self.assertEqual(self.link(self.ptt("Siebenmann Gebr.", "Oberthor", "226"), ab), {"pers", "firm"})


class ZuerichMoeglichTest(LinkCase, unittest.TestCase):
    """Zürich, Stichprobe 29.11.2026 (data/review/m2_stichprobe.csv Nr. 369, 370, 373)."""

    def test_same_forename_at_another_street_is_no_further_entry(self):
        carl = self.ab("carl", "Meyer", "Dr. Carl", street="Hottingerstrasse", no="20")
        carl["alliance_name"] = "Hürlimann"
        karl = self.ab("karl", "Meier", "Karl", street="Schienengasse", no="20",
                       text="— Karl, Abfuhrarbeiter, III Schienengasse 20.")
        karl["occupation"] = "Abfuhrarbeiter"
        ab = [carl, karl]
        # Meier ist häufig: weitere Personen dieses Namens im Band
        ab += [self.ab(f"m{i}", "Meier", fn, street="Langstrasse", no=str(i))
               for i, fn in enumerate(("Anna", "Emil", "Fritz", "Hans", "Otto", "Paul"))]
        p = self.ptt("Meyer-Hürlimann", "Hottingerstr.", "20", name2="Dr. med.", entity_type="person")
        p["surname"], p["alliance_name"] = "Meyer", "Hürlimann"
        self.assertEqual(self.link(p, ab), {"carl"})

    def test_same_forename_at_another_street_only_for_rare_names(self):
        from link_ptt_ab import forename_tokens, same_house_or_name, skey
        from link_ptt_ab import stems
        def rec(st, occ=""):
            return {"_fn": forename_tokens("Karl"), "_st": skey(st), "_no": "20", "_occ": stems(occ)}
        arzt = rec("Hottingerstrasse", "Arzt")
        self.assertTrue(same_house_or_name(rec("Schienengasse", "Abfuhrarbeiter"), arzt))
        self.assertFalse(same_house_or_name(rec("Schienengasse", "Abfuhrarbeiter"), arzt, common=True))
        # gleicher Beruf oder keiner: dieselbe Person an zweiter Adresse («Wölfer, Louis, Sattler»)
        self.assertTrue(same_house_or_name(rec("Strehlgasse", "Sattler"), rec("Schipfe", "Sattlermeister"), common=True))
        self.assertTrue(same_house_or_name(rec("Schienengasse"), arzt, common=True))

    def test_filiale_is_a_generic_firm_word(self):
        ab = [self.ab("gas", "Filiale der Gasfabrik", street="Bahnhofstr.", no="92", entry_type="firma")]
        self.assertEqual(self.link(self.ptt("Filiale Manegg", "Wollishofen", ""), ab), set())


class BernQuarterTest(unittest.TestCase):
    """Bern 1883–1914: das Quartier steht oft vor der Strasse und trennte Einträge derselben Person (J. H. Graf 1907)."""

    def test_drop_quarter(self):
        from link_ptt_ab import drop_quarter, skey
        self.assertEqual(skey(drop_quarter("Breitenr., Wylerstr.", "Bern")), skey("Wylerstr."))
        self.assertEqual(drop_quarter("Lgg., Hallerstr", "Bern"), "Hallerstr")
        self.assertEqual(drop_quarter("Längg., Abl. Mtzg", "Bern"), "Längg.")            # Ablage: das Quartier bleibt
        self.assertEqual(drop_quarter("Holligen, Ablage b. S. Friedli", "Bern"), "Holligen")
        self.assertEqual(drop_quarter("Stalden, Läuferpl", "Bern"), "Stalden, Läuferpl")  # Stalden ist eine Strasse
        self.assertEqual(drop_quarter("Breitenr., Wylerstr.", "Zürich"), "Breitenr., Wylerstr.")
