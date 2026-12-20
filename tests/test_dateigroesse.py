"""GitHub nimmt keine Datei über 100 MB an; ein Push mit so einer Datei scheitert erst beim Server.

Am 23.11.2026 hielt data/norm/ab_entries.csv (98,5 MB) die Zürcher Bände 1903–1907 auf: mit 1903 wäre sie über
100 MB gewachsen. Seither liegt sie gepackt als ab_entries.csv.gz. Die Grenze hier liegt bei 90 MB, damit eine
wachsende Datei auffällt, bevor der Push scheitert; dann gehört sie gepackt (common.write_csv packt bei .gz) oder
geteilt (common.write_parts). Seit 04.12.2026 liegen die Adressbuch-Einträge je Stadt in data/norm/ab_entries/
(gepackt zusammen 91 MB).
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import config, open_csv, write_parts  # noqa: E402

GRENZE = 90_000_000


class Dateigroesse(unittest.TestCase):
    def test_keine_datendatei_ueber_90_mb(self):
        zu_gross = [
            (str(p.relative_to(ROOT)), p.stat().st_size)
            for d in ("data", "links", "site")
            for p in (ROOT / d).rglob("*")
            if p.is_file() and p.stat().st_size > GRENZE
        ]
        self.assertEqual(zu_gross, [], "über 90 MB, als .gz ablegen oder teilen")

    def test_paare_je_stadt(self):
        """Seit 16.12.2026 je Stadt: als eine Datei wären die Paare 106 MB gross."""
        d = ROOT / "links" / "ptt_ab"
        self.assertEqual({p.name.removesuffix(".csv.gz") for p in d.iterdir()}, {c["id"] for c in config()["city"]})
        for p in ("ptt_ab.csv", "ptt_ab.csv.gz"):
            self.assertFalse((ROOT / "links" / p).exists(), p)

    def test_adressbuecher_je_stadt(self):
        norm = ROOT / "data" / "norm"
        self.assertEqual({p.name.removesuffix(".csv.gz") for p in (norm / "ab_entries").iterdir()},
                         {c["id"] for c in config()["city"]})
        self.assertFalse((norm / "ab_entries.csv.gz").exists())

    def test_zuzuege_je_stadt_und_jahrzehnt(self):
        """Seit 20.12.2026 geteilt: in einer Datei 55 MB (GitHub warnt ab 50 MB), allein Zürich 44 MB."""
        d = ROOT / "links" / "zuzuege"
        cities = {c["id"] for c in config()["city"]}
        for p in d.iterdir():
            city, _, decade = p.name.removesuffix(".csv.gz").partition("-")
            self.assertIn(city, cities, p.name)
            self.assertRegex(decade, r"^1[89]\d0$", p.name)
            self.assertLess(p.stat().st_size, 30_000_000, p.name)
        self.assertFalse((ROOT / "links" / "zuzuege.csv.gz").exists())

    def test_teile_mit_funktion(self):
        rows = [{"id": "a:1", "year": "1861"}, {"id": "a:2", "year": "1875"}]
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "t"
            write_parts(d, ["id", "year"], rows, lambda r: f"{r['id'][0]}-{r['year'][:3]}0")
            self.assertEqual(sorted(p.name for p in d.iterdir()), ["a-1860.csv.gz", "a-1870.csv.gz"])
            self.assertEqual(open_csv(d), rows)

    def test_teile_lesen_sich_wie_eine_tabelle(self):
        rows = [{"id": "a:1", "city": "a"}, {"id": "b:1", "city": "b"}, {"id": "b:2", "city": "b"}]
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "t"
            write_parts(d, ["id", "city"], rows + [{"id": "c:1", "city": "c"}], "city")
            write_parts(d, ["id", "city"], rows, "city")
            self.assertEqual(sorted(p.name for p in d.iterdir()), ["a.csv.gz", "b.csv.gz"])
            self.assertEqual(open_csv(d), rows)


if __name__ == "__main__":
    unittest.main()
