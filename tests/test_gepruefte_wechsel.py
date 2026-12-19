"""Ortswechsel der geprüften Personen (scripts/migration.py, checked_moves)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import migration  # noqa: E402
from migration import checked_moves  # noqa: E402


def stays(*spans):
    out = {}
    for muni, a, b in spans:
        for y in range(a, b + 1):
            out.setdefault(y, set()).add(muni)
    return out


class CheckedMoves(unittest.TestCase):
    def test_both_ways_count(self):  # Ernst Alfred Stückelberg
        self.assertEqual(checked_moves(stays(("Basel", 1890, 1892), ("Zürich", 1893, 1903), ("Basel", 1904, 1913))),
                         [("Basel", 1892, "Zürich", 1893, True), ("Zürich", 1903, "Basel", 1904, True)])

    def test_simple_move(self):
        self.assertEqual(checked_moves(stays(("Basel", 1903, 1908), ("Zürich", 1909, 1914))),
                         [("Basel", 1908, "Zürich", 1909, False)])

    def test_transition_year_belongs_to_the_new_place(self):  # Werner Krebs, 1897 in beiden Büchern
        self.assertEqual(checked_moves(stays(("Bern", 1880, 1886), ("Zürich", 1887, 1897), ("Bern", 1897, 1914))),
                         [("Bern", 1886, "Zürich", 1887, True), ("Zürich", 1896, "Bern", 1897, True)])

    def test_two_homes_are_no_move(self):  # Bundesrat Brenner: Bern und Basel zugleich
        self.assertEqual(checked_moves({1908: {"Bern"}, 1909: {"Bern", "Basel"}, 1910: {"Bern"}, 1911: {"Basel"}}), [])
        self.assertEqual(checked_moves(stays(("Basel", 1895, 1914), ("Zürich", 1897, 1913))), [])

    def test_long_gap_is_dropped(self):  # Jakob Frey: Basel 1865, Bern erst wieder 1875
        self.assertEqual(checked_moves({1861: {"Bern"}, 1865: {"Basel"}, 1875: {"Bern"}}), [("Bern", 1861, "Basel", 1865, True)])

    def test_checked_long_gap_counts(self):  # Emil Rott: Bern 1879, Bundesgerichtsschreiber in Lausanne ab 1880
        st = {1879: {"Bern"}, 1896: {"Lausanne"}}
        self.assertEqual(checked_moves(st), [])
        self.assertEqual(checked_moves(st, frozenset({("Bern", 1879, "Lausanne", 1896)})), [("Bern", 1879, "Lausanne", 1896, False)])
        self.assertEqual(checked_moves(st, frozenset({("Bern", 1879, "Lausanne", 1907)})), [])  # nur genau der geprüfte Wechsel

    def test_moves_before_two_homes_still_count(self):  # Brenner zog 1897 nach Bern, ab 1909 steht er in beiden Büchern
        self.assertEqual(checked_moves(stays(("Basel", 1890, 1897), ("Bern", 1897, 1912), ("Basel", 1909, 1909))),
                         [("Basel", 1896, "Bern", 1897, False)])


class OfficeLists(unittest.TestCase):
    """Ein Behördenverzeichnis nennt ein Amt, keinen Wohnort (Alfred Escher, eidg. Schulrat, im Basler Band 1862)."""

    def setUp(self):
        auth = [{"id": "basel:C00313-1862", "hls_id": "003626", "hls_check": "bestätigt: eidg. Behörde"},
                {"id": "zuerich:1867-einwohner-078-036", "hls_id": "003626", "hls_check": "bestätigt: Belvoir"}]
        ents = [{"record_id": "basel:C00313-1862", "entity_id": "e1", "source": "", "year": "1862", "municipality": "Basel"},
                {"record_id": "zuerich:1867-einwohner-078-036", "entity_id": "e2", "source": "", "year": "1867",
                 "municipality": "Zürich"}]
        self.saved = migration.open_csv, migration.iter_csv, set(migration.OFFICE)
        migration.open_csv = lambda path: [] if path == migration.LONG_GAP_REVIEW else auth
        migration.iter_csv = lambda path: iter(ents)
        self.auth = {"e1": {"hls_id": "003626"}, "e2": {"hls_id": "003626"}}
        self.ents = {"e1": {"id": "e1"}, "e2": {"id": "e2"}}

    def tearDown(self):
        migration.open_csv, migration.iter_csv, office = self.saved
        migration.OFFICE.clear()
        migration.OFFICE.update(office)

    def test_office_list_is_no_residence(self):
        migration.OFFICE.add("basel:C00313-1862")
        self.assertEqual(migration.checked_pairs(self.auth, self.ents), [])

    def test_same_entries_without_office_make_a_move(self):  # Gegenprobe: ohne die Regel zählt der Weg
        self.assertEqual(len(migration.checked_pairs(self.auth, self.ents)), 1)


if __name__ == "__main__":
    unittest.main()
