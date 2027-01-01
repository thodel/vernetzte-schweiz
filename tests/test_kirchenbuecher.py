import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from kirchenbuecher_link import FIELDS, PARISHES, TIERS, rows  # noqa: E402


def link(p, g, *records, q="ab"):
    return {"p": p, "g": g, "ym": 1863, "q": q, "why": [g], "r": [[1865, r, ""] for r in records]}


class ChurchBooksTest(unittest.TestCase):
    def test_best_tier_per_person_and_entity(self):
        out = rows([link("a", "möglich", "r1"), link("a", "sicher", "r2")], {"a": "A B"}, {"a": "C D"}, {"r1": "e1", "r2": "e1"})
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0]["stufe"], out[0]["beleg"], out[0]["eintraege"]), ("sicher", "sicher", "r1 r2"))

    def test_record_without_entity_is_dropped(self):
        self.assertEqual(rows([link("a", "sicher", "r9")], {"a": "A"}, {}, {}), [])

    def test_committed_file(self):
        with open(ROOT / "links" / "kirchenbuecher_personen.csv", encoding="utf-8", newline="") as f:
            r = list(csv.DictReader(f))
        self.assertEqual(list(r[0]), FIELDS)
        self.assertEqual(len({(x["pfarrei"], x["entity_id"], x["person"]) for x in r}), len(r))
        for x in r:
            self.assertIn(x["stufe"], TIERS)
            self.assertIn(x["pfarrei"], PARISHES)
            self.assertTrue(x["beleg"] and x["name"])
            if x["stufe"] != "möglich":
                self.assertIn("Heimatort im Adressbuch «", x["beleg"])

    def test_strings_in_all_languages(self):
        for lang in ("de", "fr", "en"):
            t = json.loads((ROOT / "site" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
            self.assertTrue({"kb_h", "kb_married", "kb_note"} <= set(t), lang)
            self.assertIn("{p}", t["kb_married"])


if __name__ == "__main__":
    unittest.main()
