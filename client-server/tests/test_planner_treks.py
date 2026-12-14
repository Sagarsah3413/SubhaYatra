import unittest

from app.planner import treks
from app.planner.data import HUBS
from app.planner.reference import PERMITS, SOURCES, TRAILHEADS


class TrekTableTests(unittest.TestCase):
    def test_all_ten_treks_present(self):
        self.assertEqual(set(treks.TREKS), {
            "ebc", "gokyo", "abc", "poon_hill", "mardi", "annapurna_circuit",
            "langtang", "manaslu", "upper_mustang", "rara"})

    def test_all_treks_pass_altitude_rule(self):
        for tid in treks.TREKS:
            self.assertEqual(treks.altitude_problems(tid), [], tid)

    def test_altitude_rule_catches_a_big_jump(self):
        bad = dict(treks.TREKS["ebc"], altitude_exceptions=set())
        treks.TREKS["_bad"] = bad
        try:
            problems = treks.altitude_problems("_bad")
        finally:
            del treks.TREKS["_bad"]
        self.assertTrue(any("Namche" in p for p in problems))

    def test_ebc_has_two_acclimatisation_days(self):
        stages = treks.TREKS["ebc"]["stages"]
        acc = [s["village"] for s in stages if s["kind"] == "acclimatise"]
        self.assertEqual(len(acc), 2)
        self.assertTrue(any("Namche" in v for v in acc))
        self.assertTrue(any("Dingboche" in v for v in acc))
        self.assertGreaterEqual(max(s["alt"] for s in stages), 5100)

    def test_stage_kinds_valid(self):
        for tid, t in treks.TREKS.items():
            for s in t["stages"]:
                self.assertIn(s["kind"], ("walk", "acclimatise", "side_trip"), tid)
                self.assertGreater(s["hours"], 0, tid)

    def test_match_by_id_and_district_keyword(self):
        self.assertIn("ebc", treks.match([{"id": 50, "name": "Namche Bazaar",
                                            "district": "solukhumbu"}]))
        self.assertEqual(treks.match([{"id": 99999, "name": "Poon Hill View Hotel",
                                       "district": "kathmandu"}]), {})
        got = treks.match([{"id": 99998, "name": "Poon Hill", "district": "myagdi"}])
        self.assertEqual(list(got), ["poon_hill"])

    def test_match_groups_places_of_one_trek(self):
        got = treks.match([{"id": 415, "name": "Langtang Valley", "district": "rasuwa"},
                           {"id": 603, "name": "Old Langtang Village", "district": "rasuwa"}])
        self.assertEqual(list(got), ["langtang"])
        self.assertEqual(len(got["langtang"]), 2)

    def test_keyword_needs_word_boundary(self):
        self.assertEqual(treks.match([{"id": 99997, "name": "Chhayanath Rara",
                                       "district": "jajarkot"}]), {})

    def test_guide_required_follows_permits(self):
        self.assertIs(treks.TREKS["ebc"]["guide_required"], False)
        self.assertIs(treks.TREKS["abc"]["guide_required"], True)
        self.assertIs(treks.TREKS["manaslu"]["guide_required"], True)
        for tid, t in treks.TREKS.items():
            want = any(PERMITS[p]["guide_required"] for p in t["permits"])
            self.assertEqual(t["guide_required"], want, tid)

    def test_access_keys_exist(self):
        for tid, t in treks.TREKS.items():
            for key in (*t["access_in"], *t["access_out"]):
                self.assertTrue(key in HUBS or key in TRAILHEADS, (tid, key))

    def test_sources_known(self):
        for tid, t in treks.TREKS.items():
            self.assertIn(t["source"], SOURCES, tid)

    def test_summary(self):
        rows = {r["id"]: r for r in treks.summary()}
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows["ebc"]["days"], len(treks.TREKS["ebc"]["stages"]))
        self.assertGreaterEqual(rows["ebc"]["max_alt"], 5300)  # EBC itself, 5,364 m
        self.assertIs(rows["abc"]["guide_required"], True)


if __name__ == "__main__":
    unittest.main()
