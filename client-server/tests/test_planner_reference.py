"""The dated reference tables behind every price and fee the planner shows."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.planner import reference as ref, rules  # noqa: E402


def _ranges(obj):
    """Every (lo, hi) tuple inside a nested table."""
    if isinstance(obj, tuple) and len(obj) == 2 and all(isinstance(x, (int, float)) for x in obj):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _ranges(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _ranges(v)


class ReferenceTests(unittest.TestCase):
    def test_every_entry_has_known_source(self):
        entries = list(ref.FLIGHTS.values()) + list(ref.ROAD.values()) + list(ref.PERMITS.values()) + [ref.TIMS]
        for e in entries:
            self.assertIn(e["source"], ref.SOURCES, e)
        for s in ref.SOURCES.values():
            self.assertTrue(s["url"].startswith("https://"), s)

    def test_ranges_are_ordered(self):
        tables = (ref.FLIGHTS, ref.ROAD, ref.LODGING, ref.TEAHOUSE, ref.FOOD_DAY, ref.GUIDE_DAY, ref.PORTER_DAY)
        for t in tables:
            for lo, hi in _ranges(t):
                self.assertGreater(lo, 0)
                self.assertLessEqual(lo, hi)

    def test_pinned_values(self):
        ktm_pkr = ref.FLIGHTS[frozenset({"kathmandu", "pokhara"})]
        self.assertEqual(ktm_pkr["foreign_usd"], (90, 145))
        self.assertEqual(ktm_pkr["nepali_npr"], (4000, 5500))
        road = ref.ROAD[frozenset({"kathmandu", "pokhara"})]
        self.assertGreaterEqual(road["fare_npr"][0], 1000)
        self.assertLessEqual(road["fare_npr"][1], 3000)
        self.assertEqual(ref.USD_NPR, 142)
        self.assertEqual(ref.CHECKED, "2026-12")
        self.assertEqual(ref.PERMITS["khumbu"]["fee"]["saarc"], 2000)

    def test_guide_rule(self):
        self.assertIs(ref.PERMITS["sagarmatha"]["guide_required"], False)
        self.assertIs(ref.PERMITS["khumbu"]["guide_required"], False)
        self.assertIs(ref.PERMITS["acap"]["guide_required"], True)
        self.assertIs(ref.PERMITS["manaslu"]["guide_required"], True)

    def test_teahouse_food_rises_with_altitude(self):
        alts = [b["max_alt"] for b in ref.TEAHOUSE]
        self.assertEqual(alts, sorted(alts))
        los = [b["meals_day"][0] for b in ref.TEAHOUSE]
        self.assertEqual(los, sorted(los))
        for b in ref.TEAHOUSE:
            if b["max_alt"] > 4000:
                self.assertNotIn("luxury", b["room"])

    def test_trailheads_have_coordinates(self):
        for key in ("syabrubesi", "besisahar", "chame", "nayapul", "kande", "manthali", "jiri",
                    "jomsom", "lukla", "talcha"):
            th = ref.TRAILHEADS[key]
            self.assertTrue(26 < th["lat"] < 31 and 80 < th["lon"] < 89, key)

    def test_rules_still_exports_permits(self):
        self.assertIs(rules.PERMITS, ref.PERMITS)
        self.assertIs(rules.TIMS, ref.TIMS)


if __name__ == "__main__":
    unittest.main()
