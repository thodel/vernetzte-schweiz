"""Rückkehrer unter den geprüften Personen (scripts/migration.py, return_moves)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from migration import return_moves  # noqa: E402


def stays(*spans):
    out = {}
    for muni, a, b in spans:
        for y in range(a, b + 1):
            out.setdefault(y, set()).add(muni)
    return out


class ReturnMoves(unittest.TestCase):
    def test_both_ways_count(self):  # Ernst Alfred Stückelberg
        self.assertEqual(return_moves(stays(("Basel", 1890, 1892), ("Zürich", 1893, 1903), ("Basel", 1904, 1913))),
                         [("Basel", 1892, "Zürich", 1893), ("Zürich", 1903, "Basel", 1904)])

    def test_simple_move_is_left_to_the_general_rule(self):
        self.assertEqual(return_moves(stays(("Basel", 1903, 1908), ("Zürich", 1909, 1914))), [])

    def test_transition_year_belongs_to_the_new_place(self):  # Werner Krebs, 1897 in beiden Büchern
        self.assertEqual(return_moves(stays(("Bern", 1880, 1886), ("Zürich", 1887, 1897), ("Bern", 1897, 1914))),
                         [("Bern", 1886, "Zürich", 1887), ("Zürich", 1896, "Bern", 1897)])

    def test_two_homes_are_no_move(self):  # Bundesrat Brenner: Bern und Basel zugleich
        self.assertEqual(return_moves({1908: {"Bern"}, 1909: {"Bern", "Basel"}, 1910: {"Bern"}, 1911: {"Basel"}}), [])
        self.assertEqual(return_moves(stays(("Basel", 1895, 1914), ("Zürich", 1897, 1913))), [])

    def test_long_gap_is_dropped(self):  # Jakob Frey: Basel 1865, Bern erst wieder 1875
        self.assertEqual(return_moves({1861: {"Bern"}, 1865: {"Basel"}, 1875: {"Bern"}}), [("Bern", 1861, "Basel", 1865)])


if __name__ == "__main__":
    unittest.main()
