"""Price ranges built from the reference tables."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.planner import pricing, reference as ref  # noqa: E402

CITY = {"name": "Thamel", "district": "kathmandu", "category": "Urban & Modern Attractions"}
TERAI = {"name": "Sauraha", "district": "chitwan", "category": "Wildlife & Conservation"}
HILL = {"name": "Bandipur", "district": "tanahun", "category": "Cultural & Religious Sites"}


class PricingTests(unittest.TestCase):
    def test_solo_pays_whole_room(self):
        room = ref.LODGING["city"]["mid"]
        self.assertEqual(pricing.stay(CITY, "mid", 1), room)
        self.assertEqual(pricing.stay(CITY, "mid", 2), (room[0] // 2, room[1] // 2))

    def test_odd_group_needs_extra_room(self):
        room = ref.LODGING["city"]["budget"]
        lo, hi = pricing.stay(CITY, "budget", 3)  # 2 rooms for 3 people
        self.assertEqual((lo, hi), (room[0] * 2 // 3, room[1] * 2 // 3))

    def test_teahouse_used_with_altitude(self):
        band = next(b for b in ref.TEAHOUSE if b["max_alt"] >= 4900)
        self.assertEqual(pricing.stay(CITY, "budget", 1, alt_m=4900), band["room"]["budget"])
        self.assertEqual(pricing.food(CITY, "budget", alt_m=4900), band["meals_day"])

    def test_luxury_falls_back_above_4000(self):
        self.assertEqual(pricing.stay(HILL, "luxury", 2, alt_m=4400), pricing.stay(HILL, "mid", 2, alt_m=4400))
        self.assertGreater(pricing.stay(HILL, "luxury", 2, alt_m=3400)[0], pricing.stay(HILL, "mid", 2, alt_m=3400)[0])

    def test_zones(self):
        self.assertEqual(pricing.zone(CITY), "city")
        self.assertEqual(pricing.zone(TERAI), "terai")
        self.assertEqual(pricing.zone(HILL), "hill")

    def test_foreign_flight_converted(self):
        leg = {"mode": "flight", "route_key": frozenset({"kathmandu", "pokhara"})}
        self.assertEqual(pricing.fare(leg, "foreign", "mid", 1), (90 * 142, 145 * 142))
        self.assertEqual(pricing.fare(leg, "nepali", "mid", 1), (4000, 5500))
        self.assertEqual(pricing.fare(leg, "saarc", "mid", 1), (4000, 5500))

    def test_road_fare_and_premium(self):
        leg = {"mode": "tourist bus", "route_key": frozenset({"kathmandu", "pokhara"})}
        self.assertEqual(pricing.fare(leg, "foreign", "mid", 1), (1000, 1600))
        self.assertEqual(pricing.fare(leg, "foreign", "luxury", 1), (1600, 3000))

    def test_private_jeep_split(self):
        leg = {"mode": "taxi", "route_key": frozenset({"kathmandu", "nagarkot"})}
        one = pricing.fare(leg, "foreign", "mid", 1)
        four = pricing.fare(leg, "foreign", "mid", 4)
        self.assertEqual(four, (one[0] // 4, one[1] // 4))

    def test_unknown_route_has_no_fare_but_a_fallback(self):
        leg = {"mode": "bus / jeep", "route_key": None, "km": 120}
        self.assertIsNone(pricing.fare(leg, "foreign", "mid", 1))
        lo, hi = pricing.fallback_fare(leg, "mid")
        self.assertTrue(0 < lo <= hi)

    def test_mid_rounds_to_500(self):
        self.assertEqual(pricing.mid((1000, 2200)), 1500)
        self.assertEqual(pricing.mid((0, 0)), 0)

    def test_guide_split_per_person(self):
        self.assertEqual(pricing.guide(10, 2), (ref.GUIDE_DAY[0] * 5, ref.GUIDE_DAY[1] * 5))
        # one porter per two travellers
        self.assertEqual(pricing.porter(4, 2), (ref.PORTER_DAY[0] * 2, ref.PORTER_DAY[1] * 2))
        self.assertEqual(pricing.porter(4, 3), (ref.PORTER_DAY[0] * 8 // 3, ref.PORTER_DAY[1] * 8 // 3))

    def test_add_and_scale(self):
        self.assertEqual(pricing.add((1, 2), (3, 4), (0, 0)), (4, 6))
        self.assertEqual(pricing.scale((100, 200), 2.5), (250, 500))

    def test_typical_prices(self):
        t = pricing.typical_prices(CITY)
        self.assertEqual(t["stay_night"], ref.LODGING["city"]["mid"])
        self.assertEqual(t["checked"], "2026-12")
        self.assertIn("url", t["source"])
        self.assertLessEqual(t["meal"][0], t["meal"][1])


if __name__ == "__main__":
    unittest.main()
