import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from build_pages import fnv, fold, name_shard  # noqa: E402


class SharedWithBrowserTest(unittest.TestCase):
    """site/assets/pages.js rechnet fold() und fnv() gleich; die Werte sind im Browser geprüft
    (10.11.2026). Ändert sich eine Seite, findet der Browser die Teile nicht mehr."""

    def test_fnv(self):
        for key, want in [("Basel|gartenstrase|24", "fb"), ("Zürich|bahnhofstrase|1", "19"),
                          ("Genève|ruedurhone|58", "ef"), ("Biel (BE)|centralstrase|38", "ef")]:
            self.assertEqual(fnv(key), want, key)

    def test_fnv_64(self):
        # 64 Teile für g/, pl/, nm/, ft/ (im Browser nachgerechnet)
        for key, want in [("Basel", fnv("Basel", 0x3F)), ("muller", fnv("muller", 0x3F))]:
            self.assertEqual(int(want, 16), int(fnv(key), 16) & 0x3F)

    def test_fold(self):
        for raw, want in [("Müller", "muller"), ("Großmann", "grossmann"), ("Œuvre", "oeuvre"),
                          ("Ægerter", "aegerter"), ("Pénard", "penard")]:
            self.assertEqual(fold(raw), want, raw)

    def test_name_shard(self):
        self.assertEqual(name_shard("von Speyr & Co."), "sp")
        self.assertEqual(name_shard("Müller"), "mu")
        self.assertEqual(name_shard("Ö"), "o_")
        self.assertEqual(name_shard("—"), "__")


# wordOk() aus pages.js in node: Vornamen in der Suche (Sprachform, Abkürzung, c/k)
WORD_OK = r"""
const fold = s => (s || "").replace(/ß/g, "ss").replace(/[æÆ]/g, "ae").replace(/[œŒ]/g, "oe")
  .toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/[^a-z]/g, "");
const src = require("fs").readFileSync(process.argv[1], "utf8");
eval(src.match(/  const ck = [\s\S]*?\n  };/)[0].replace(/const (ck|wordOk) /g, "var $1 "));
const groups = new Map([["charles", 1], ["carl", 1], ["karl", 1]]);
console.log(JSON.stringify(JSON.parse(process.argv[2]).map(([w, l]) => wordOk(w, l, "", groups))));
"""


@unittest.skipUnless(shutil.which("node"), "node fehlt")
class ForenameSearchTest(unittest.TestCase):
    def test_abbreviations_and_c_k(self):
        cases = [("jakob", "Häuselmann, Jac.", True), ("jakob", "Wehrli, Jak.", True), ("jakob", "Müller, Jacob", True),
                 ("jac", "Wehrli, Jakob", True), ("konrad", "Meier, Conr.", True), ("adolf", "Häuselmann, Ad.", True),
                 ("charles", "Burckhardt, Carl", True), ("rudolf", "Roth, Rud.", True),
                 ("jakob", "Wehrli, Joh.", False), ("jakob", "Wehrli, J.", False), ("rudolf", "Roth, Rosa", False),
                 ("konrad", "Meier & Co.", False)]  # «Co.» im Firmennamen ist kein Vorname
        js = Path(__file__).resolve().parent.parent / "site" / "assets" / "pages.js"
        out = subprocess.run(["node", "-e", WORD_OK, str(js), json.dumps([c[:2] for c in cases])],
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(dict(zip(cases, json.loads(out))), {c: c[2] for c in cases})


if __name__ == "__main__":
    unittest.main()
