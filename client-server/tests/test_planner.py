"""
Tests for the Nepal-aware trip planner (app/planner).

Stdlib only. Planning is pure and reads the bundled dataset, so no DB rows are
created. Run from client-server/:
    python -m unittest tests.test_planner -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.planner import data, routing, rules  # noqa: E402

# Dataset ids (destination_id == Place.id).
EVEREST = 1
KTM_DURBAR = 432
CHITWAN = 462
LUMBINI = 862
POKHARA = 783
GHANDRUK = 785
JOMSOM = 799


class RoutingTests(unittest.TestCase):
    def test_get_place_unknown_returns_none(self):
        self.assertIsNone(data.get_place(999999))
        self.assertIsNone(data.get_place("nope"))

    def test_get_place_has_planning_fields(self):
        p = data.get_place(CHITWAN)
        self.assertEqual(p["id"], CHITWAN)
        self.assertEqual(p["district"], "chitwan")
        self.assertIsNotNone(p["lat"])
        self.assertIsInstance(p["activities"], list)
        self.assertIsInstance(p["hotels"], list)

    def test_leg_ktm_pokhara_uses_curated_table(self):
        leg = routing.leg(data.HUBS["kathmandu"], data.get_place(POKHARA))
        self.assertEqual(leg["mode"], "tourist bus")
        self.assertEqual(leg["hours"], 7)
        self.assertEqual(leg["alt_mode"], "flight")
        self.assertEqual(leg["alt_hours"], 0.5)

    def test_leg_fallback_haversine(self):
        a = {"name": "A", "lat": 27.0, "lon": 85.0, "access_type": "Road"}
        b = {"name": "B", "lat": 27.0, "lon": 85.5, "access_type": "Road"}
        leg = routing.leg(a, b)
        km = routing.haversine_km(27.0, 85.0, 27.0, 85.5)
        expected = max(0.5, round(km * 1.5 / 30 * 2) / 2)
        self.assertEqual(leg["hours"], expected)
        self.assertGreater(leg["km"], km)  # road km > straight line

    def test_leg_flyin_is_flight(self):
        leg = routing.leg(data.HUBS["pokhara"], data.get_place(JOMSOM))
        self.assertIn("flight", leg["mode"])

    def test_leg_without_coords_has_default(self):
        a = {"name": "A", "lat": None, "lon": None, "access_type": "Road"}
        leg = routing.leg(a, data.HUBS["kathmandu"])
        self.assertEqual(leg["hours"], 6)
        self.assertTrue(leg["note"])

    def test_order_route_no_backtrack(self):
        stops = [data.get_place(i) for i in (LUMBINI, POKHARA, CHITWAN)]
        order = [p["id"] for p in routing.order_route(data.HUBS["kathmandu"], stops)]
        self.assertIn(order, ([CHITWAN, LUMBINI, POKHARA], [POKHARA, LUMBINI, CHITWAN]))


class RulesTests(unittest.TestCase):
    def test_everest_permits_foreign(self):
        permits = {p["code"]: p for p in rules.permits_for([data.get_place(EVEREST)], "foreign")}
        self.assertEqual(permits["sagarmatha"]["fee_npr"], 3000)
        self.assertEqual(permits["khumbu"]["fee_npr"], 3000)
        self.assertNotIn("tims", permits)

    def test_annapurna_foreign_includes_tims(self):
        codes = {p["code"] for p in rules.permits_for([data.get_place(GHANDRUK)], "foreign")}
        self.assertIn("acap", codes)
        self.assertIn("tims", codes)

    def test_nepali_pays_less(self):
        places = [data.get_place(EVEREST), data.get_place(GHANDRUK)]
        foreign = sum(p["fee_npr"] for p in rules.permits_for(places, "foreign"))
        nepali = sum(p["fee_npr"] for p in rules.permits_for(places, "nepali"))
        self.assertLess(nepali, foreign)

    def test_permits_deduplicated(self):
        places = [data.get_place(EVEREST), data.get_place(EVEREST)]
        codes = [p["code"] for p in rules.permits_for(places, "foreign")]
        self.assertEqual(len(codes), len(set(codes)))

    def test_city_needs_no_permit(self):
        self.assertEqual(rules.permits_for([data.get_place(KTM_DURBAR)], "foreign"), [])

    def test_month_out_of_season_false(self):
        self.assertFalse(rules.in_season(data.get_place(EVEREST), 7))
        self.assertTrue(rules.in_season(data.get_place(EVEREST), 10))
        self.assertIsNone(rules.in_season(data.get_place(EVEREST), None))

    def test_everest_is_high_altitude(self):
        self.assertTrue(rules.is_high_altitude(data.get_place(EVEREST)))
        self.assertFalse(rules.is_high_altitude(data.get_place(CHITWAN)))

    def test_daily_cost_tiers_increase(self):
        p = data.get_place(CHITWAN)
        totals = [sum(rules.daily_cost(p, t, "foreign").values()) for t in ("budget", "mid", "luxury")]
        self.assertEqual(totals, sorted(totals))
        self.assertGreater(totals[0], 0)

    def test_flight_costs_more_for_foreigners(self):
        flight = {"mode": "flight", "hours": 0.5}
        self.assertGreater(rules.leg_cost(flight, "mid", "foreign"),
                           rules.leg_cost(flight, "mid", "nepali"))


if __name__ == "__main__":
    unittest.main()
