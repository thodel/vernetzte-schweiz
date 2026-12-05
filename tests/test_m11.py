"""M11 (Migration nach 1914): Überschriften der Neulesung, Berufswort, Vorname, Zuweisungsfehler."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from ptt_migration_b import compatible, given_occ, occ_word, same_rest  # noqa: E402
from ptt_orte_vlm import clean_heading  # noqa: E402


class CleanHeading(unittest.TestCase):
    def test_vorwahl_und_register(self):
        self.assertEqual(clean_heading("ZÜRICH 051"), ("ZÜRICH", "051"))
        self.assertEqual(clean_heading("Vevey Ha-La"), ("Vevey", ""))
        self.assertEqual(clean_heading("K - N Kreuzlingen"), ("Kreuzlingen", ""))
        self.assertEqual(clean_heading("S Thun"), ("Thun", ""))
        self.assertEqual(clean_heading("BRUGG S-Z"), ("BRUGG", ""))
        self.assertEqual(clean_heading("ZUG 4"), ("ZUG", ""))

    def test_schreibweisen(self):
        self.assertEqual(clean_heading("MURI B. BERN 031"), ("Muri bei Bern, BE", "031"))
        self.assertEqual(clean_heading("Biel Ca-Co (Bienne)")[0], "Biel BE")
        self.assertEqual(clean_heading("Muri (Aarg.)")[0], "Muri (Aarg.)")
        self.assertEqual(clean_heading("La Chaux-de-Fonds")[0], "La Chaux-de-Fonds")


class Anschluss(unittest.TestCase):
    def test_titel_ist_kein_beruf(self):
        self.assertEqual(occ_word("Dr. prakt. Arzt"), "prakt")
        self.assertEqual(occ_word("Dr. rer. pol."), "")
        self.assertNotEqual(occ_word("Dr. Advokat"), occ_word("Dr. h. c. Ing. Bureau"))

    def test_anrede_ist_kein_vorname(self):
        self.assertEqual(given_occ("Arnold | Frau Ida | Pension | Ottikerstr. 19")[0], "ida")
        self.assertFalse(compatible(given_occ("Arnold | Frau Ida | Pension")[0], given_occ("Arnold-Gass | Frau Therese | Pension")[0]))
        self.assertTrue(compatible("h", "hans"))

    def test_gleiche_zeile_an_zwei_orten(self):
        self.assertTrue(same_rest("Bichsel | Otto | Gutsbesitzer, Uetigen", "Bichsel | Otto | Gutsbesitzer, Uetigen"))
        self.assertFalse(same_rest("Lang | Ernst | Kfm. | Büchelstr. 8", "Lang | Ernst | Kfm. | Th.-Bornhauser-Str. 24"))


if __name__ == "__main__":
    unittest.main()
