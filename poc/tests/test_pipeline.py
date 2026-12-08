"""Run: python -m unittest discover -s tests   (from the poc/ folder)"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_data as bd  # noqa: E402

_ROOT = Path(__file__).resolve().parents[2]
# Latest export first; fall back to the original 14-response Google Form export.
SURVEY = next((p for p in (_ROOT / "ewaste.xlsx", _ROOT / "Untitled form (Responses).xlsx") if p.exists()),
              _ROOT / "ewaste.xlsx")


class WilsonTests(unittest.TestCase):
    def test_known_value(self):
        # 9/14, hand-computed earlier: 38.8% – 83.7%
        lo, hi = bd.wilson(9, 14)
        self.assertAlmostEqual(lo, 0.388, places=3)
        self.assertAlmostEqual(hi, 0.837, places=3)

    def test_bounds(self):
        self.assertEqual(bd.wilson(0, 0), (0.0, 0.0))
        lo, hi = bd.wilson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertTrue(0 < hi < 1)


class ParsingTests(unittest.TestCase):
    def test_split_multi(self):
        self.assertEqual(bd.split_multi("Mobile phones, Laptops / Computers"), ["Mobile phones", "Laptops / Computers"])
        self.assertEqual(bd.split_multi(""), [])

    def test_timestamp(self):
        self.assertEqual(bd.parse_timestamp("46351.5"), "2026-11-25T12:00:00")
        self.assertIsNone(bd.parse_timestamp(""))

    def test_swapped_serial_dates_repaired(self):
        # 46034.5 = 2026-01-12 12:00 as read; real date 2026-12-01 (month-first export, day-first locale)
        body = [["46034.5"], ["11/25/2026 19:45:06"]]
        recs = [{"id": 1, "timestamp": bd.parse_timestamp("46034.5")},
                {"id": 2, "timestamp": bd.parse_timestamp("11/25/2026 19:45:06")}]
        repairs = bd.fix_swapped_serial_dates(body, 0, recs)
        self.assertEqual(recs[0]["timestamp"], "2026-12-01T12:00:00")
        self.assertEqual(recs[1]["timestamp"], "2026-11-25T19:45:06")
        self.assertEqual(len(repairs), 1)

    def test_serial_dates_untouched_without_month_first_text(self):
        recs = [{"id": 1, "timestamp": bd.parse_timestamp("46034.5")}]
        self.assertEqual(bd.fix_swapped_serial_dates([["46034.5"]], 0, recs), [])
        self.assertEqual(recs[0]["timestamp"], "2026-01-12T12:00:00")


@unittest.skipUnless(SURVEY.exists(), "survey export not present")
class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = bd.build(SURVEY)

    def test_counts_sum(self):
        for key, s in self.payload["summary"].items():
            if not s["multi"]:
                self.assertEqual(sum(r["count"] for r in s["rows"]), s["answered"], key)

    def test_bad_pins_flagged(self):
        flagged = {q["id"] for q in self.payload["quality"] if q["field"] == "pin"}
        for r in self.payload["records"]:
            self.assertNotRegex(r["pin"], r"\.0$")  # float artefact stripped
            if not r["pin"].isdigit() or len(r["pin"]) != 6:
                self.assertIn(r["id"], flagged)

    def test_timestamps_chronological(self):
        stamps = [r["timestamp"] for r in self.payload["records"]]
        self.assertEqual(stamps, sorted(stamps))  # export rows are in submission order

    def test_shares_consistent(self):
        for s in self.payload["summary"].values():
            for r in s["rows"]:
                self.assertTrue(math.isclose(r["share"], r["count"] / s["answered"]))
                self.assertLessEqual(r["ci_low"], r["share"])
                self.assertGreaterEqual(r["ci_high"], r["share"])


if __name__ == "__main__":
    unittest.main()
