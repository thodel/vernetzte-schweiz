import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from ingest_ab import is_person  # noqa: E402


def row(surname, forename, occupation, text):
    return {"surname": surname, "forename": forename, "occupation_raw": occupation, "text": text}


class IsPersonTest(unittest.TestCase):
    def test_employees_and_partners(self):
        for r in (row("Funk", "Fritz", "in Firma Brown Boveri & Cie.", "Funk, Fritz, in Firma Brown Boveri & Cie., Schulhausplatz"),
                  row("Ott", "Emil", "Kanzlist beim Wasserwerk", "— Emil, Kanzlist beim Wasserwerk, 2 Lavaterstrasse 41."),
                  row("Berger", "Louis", "empl. de banque", "— Louis, empl. de banque, Chailly.")):
            self.assertTrue(is_person(r, "zuerich"))

    def test_firms_stay(self):
        for r in (row("Bank", "Eidgenössische", "Comptoir", "Bank, Eidgenössische. Comptoir in Zürich. 4 bei der kathol. Kirche."),
                  row("Schäfer", "Ad", "Baumeister", "*Schäfer, Ad. & Cie. Buchserstraße 975."),
                  row("Gericke", "Walth", "Maschinenfabrik u. Mühlenbau", "Gericke, Walth., Maschinenfabrik u. Mühlenbau, III Sihlquai 252.")):
            self.assertFalse(is_person(r, "zuerich"))
        self.assertFalse(is_person(row("Schmidt", "Fritz", "Techniker", "Fritz Schmidt, Techniker. E. Fritz Schmidt."), "basel"))


if __name__ == "__main__":
    unittest.main()
