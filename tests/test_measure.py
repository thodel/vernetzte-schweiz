import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from build_site import latest_precision  # noqa: E402


class LatestPrecisionTest(unittest.TestCase):
    """Nach der Übernahme neuer Bände zählt auf der Seite die neu gezogene Stichprobe, nicht die erste in der Datei."""

    strata = [
        {"city": "basel", "tier": "möglich", "low": .9, "high": .9, "n": 20, "bis_nr": 580},
        {"city": "basel", "tier": "möglich", "low": .8, "high": .95, "n": 20, "bis_nr": 300},
        {"city": "basel", "tier": "sicher", "low": .85, "high": .85, "n": 20, "bis_nr": 320},
        {"city": "basel", "tier": "sicher", "low": 1, "high": 1, "n": 20, "bis_nr": 540},
    ]

    def test_latest(self):
        self.assertEqual(latest_precision(self.strata, "basel", "möglich")["low"], .9)
        self.assertEqual(latest_precision(self.strata, "basel", "sicher")["low"], 1)

    def test_unmeasured(self):
        self.assertIsNone(latest_precision(self.strata, "baden", "sicher"))


if __name__ == "__main__":
    unittest.main()
