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

from app.planner import data, engine, pricing, reference, routing, rules, treks  # noqa: E402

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
        self.assertEqual(leg["hours_range"], (7, 9))
        self.assertEqual(leg["hours"], 8)
        self.assertEqual(leg["alt_mode"], "flight")
        self.assertEqual(leg["alt_hours"], 0.5)
        self.assertEqual(leg["route_key"], frozenset({"kathmandu", "pokhara"}))
        self.assertTrue(leg["monsoon_risk"])

    def test_leg_fallback_haversine(self):
        a = {"name": "A", "lat": 27.0, "lon": 85.0, "access_type": "Road"}
        b = {"name": "B", "lat": 27.0, "lon": 85.5, "access_type": "Road"}
        leg = routing.leg(a, b)
        km = routing.haversine_km(27.0, 85.0, 27.0, 85.5)
        expected = max(0.5, round(km * 1.5 / 40 * 2) / 2)  # Terai latitude: 40 km/h
        self.assertEqual(leg["hours"], expected)
        self.assertGreater(leg["km"], km)  # road km > straight line

    def test_leg_flyin_is_flight(self):
        leg = routing.leg(data.HUBS["pokhara"], data.get_place(JOMSOM))
        self.assertIn("flight", leg["mode"])

    def test_leg_return_from_flyin_is_flight(self):
        leg = routing.leg(data.get_place(EVEREST), data.HUBS["kathmandu"], 12)  # off month: direct flight
        self.assertIn("flight", leg["mode"])
        self.assertLessEqual(leg["hours"], 4)

    def test_leg_flyin_from_other_hub_connects_by_air(self):
        leg = routing.leg(data.HUBS["pokhara"], data.get_place(EVEREST), 12)  # off month: direct flight
        self.assertIn("flight", leg["mode"])
        self.assertLessEqual(leg["hours"], 6)

    def test_leg_without_coords_has_default(self):
        a = {"name": "A", "lat": None, "lon": None, "access_type": "Road"}
        leg = routing.leg(a, data.HUBS["kathmandu"])
        self.assertEqual(leg["hours"], 6)
        self.assertTrue(leg["note"])

    def test_segment_uses_reference_road(self):
        seg = routing.segment("kathmandu", "syabrubesi")
        self.assertEqual(seg["hours_range"], reference.ROAD[frozenset({"kathmandu", "syabrubesi"})]["hours"])
        self.assertEqual(seg["route_key"], frozenset({"kathmandu", "syabrubesi"}))
        self.assertEqual(seg["to"], "Syabrubesi")

    def test_lukla_peak_month_goes_via_manthali(self):
        seg = routing.segment("kathmandu", "lukla", month=10)
        self.assertEqual(len(seg["legs"]), 2)
        self.assertEqual(seg["legs"][0]["route_key"], frozenset({"kathmandu", "manthali"}))
        self.assertIn("flight", seg["legs"][1]["mode"])
        self.assertIn("Manthali", seg["note"])
        self.assertEqual(seg["hours"], sum(l["hours"] for l in seg["legs"]))

    def test_lukla_return_in_peak_month_also_via_manthali(self):
        seg = routing.segment("lukla", "kathmandu", month=4)
        self.assertEqual(len(seg["legs"]), 2)
        self.assertIn("flight", seg["legs"][0]["mode"])

    def test_lukla_off_month_flies_from_kathmandu(self):
        seg = routing.segment("kathmandu", "lukla", month=1)
        self.assertEqual(len(seg["legs"]), 1)
        self.assertEqual(seg["route_key"], frozenset({"kathmandu", "lukla"}))
        self.assertIn("flight", seg["mode"])

    def test_lukla_without_month_assumes_manthali(self):
        seg = routing.segment("kathmandu", "lukla")
        self.assertEqual(len(seg["legs"]), 2)
        self.assertIn("Kathmandu", seg["note"])
        self.assertIn("Manthali", seg["note"])

    def test_fallback_speed_is_slower_in_hills(self):
        hill_a = {"name": "H1", "lat": 28.4, "lon": 83.0, "district": "myagdi", "access_type": "Road"}
        hill_b = {"name": "H2", "lat": 28.4, "lon": 84.0, "district": "lamjung", "access_type": "Road"}
        ter_a = {"name": "T1", "lat": 26.7, "lon": 86.0, "district": "siraha", "access_type": "Road"}
        ter_b = {"name": "T2", "lat": 26.7, "lon": 87.0, "district": "sunsari", "access_type": "Road"}
        self.assertGreater(routing.leg(hill_a, hill_b)["hours"], routing.leg(ter_a, ter_b)["hours"])

    def test_leg_to_trailhead_uses_reference(self):
        syabru = {"name": "Syabrubesi village", "lat": 28.162, "lon": 85.346, "district": "rasuwa", "access_type": "Road"}
        leg = routing.leg(data.HUBS["kathmandu"], syabru)
        self.assertEqual(leg["route_key"], frozenset({"kathmandu", "syabrubesi"}))

    def test_existing_leg_keys_kept(self):
        leg = routing.leg(data.HUBS["kathmandu"], data.get_place(POKHARA))
        for k in ("from", "to", "mode", "hours", "km", "note", "alt_mode", "alt_hours"):
            self.assertIn(k, leg)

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

    def test_pokhara_is_city_not_mountain(self):
        self.assertEqual(rules.zone(data.get_place(POKHARA)), "city")

    def test_flight_costs_more_for_foreigners(self):
        flight = {"mode": "flight", "hours": 0.5}
        self.assertGreater(rules.leg_cost(flight, "mid", "foreign"),
                           rules.leg_cost(flight, "mid", "nepali"))


class EngineTests(unittest.TestCase):
    def _plan(self, **kw):
        req = {"place_ids": [], "days": 7, "month": 10, "start": "kathmandu",
               "pace": "balanced", "tier": "mid", "group": "foreign", "travellers": 2}
        req.update(kw)
        return engine.build_plan(req)

    def test_plan_ktm_pokhara_chitwan_7_days(self):
        plan = self._plan(place_ids=[POKHARA, CHITWAN])
        self.assertEqual(len(plan["dailyPlan"]), 7)
        self.assertEqual([d["day"] for d in plan["dailyPlan"]], list(range(1, 8)))
        self.assertEqual(plan["dailyPlan"][-1]["kind"], "return")
        self.assertGreater(plan["costs"]["total"], 0)
        self.assertEqual(plan["costs"]["total"], plan["costs"]["per_person"] * 2)
        self.assertEqual({r["id"] for r in plan["route"]}, {POKHARA, CHITWAN})

    def test_plan_adds_acclimatise_day_for_everest(self):
        plan = self._plan(place_ids=[EVEREST], days=14)
        kinds = [d["kind"] for d in plan["dailyPlan"]]
        self.assertIn("acclimatise", kinds)
        first = plan["dailyPlan"][0]["activities"][0]
        self.assertIn("Lukla", first)

    def test_plan_flyin_adds_buffer(self):
        plan = self._plan(place_ids=[JOMSOM], days=7)
        self.assertIn("buffer", [d["kind"] for d in plan["dailyPlan"]])

    def test_plan_trims_when_days_short(self):
        plan = self._plan(place_ids=[POKHARA, CHITWAN, LUMBINI, JOMSOM], days=4)
        self.assertEqual(len(plan["dailyPlan"]), 4)
        self.assertTrue(any("dropped" in w.lower() for w in plan["warnings"]))
        last = plan["dailyPlan"][-1]
        self.assertEqual(last["kind"], "return")
        self.assertIsNotNone(last["transfer"])
        self.assertEqual(last["place"]["name"], "Kathmandu")
        stays = sum(r["nights"] for r in plan["route"])
        self.assertLessEqual(stays, 4)

    def test_plan_below_minimum_raises(self):
        with self.assertRaises(ValueError) as ctx:
            self._plan(place_ids=[EVEREST], days=2)
        self.assertIn("at least", str(ctx.exception))

    def test_plan_rejects_too_many_places(self):
        ids = [p["id"] for p in data.all_places()[:engine.MAX_PLACES + 1]]
        with self.assertRaises(ValueError):
            self._plan(place_ids=ids, days=45)

    def test_unknown_ids_warning_capped(self):
        plan = self._plan(place_ids=[POKHARA] + list(range(900000, 900100)))
        self.assertLessEqual(len(plan["warnings"]), 2)

    def test_bad_field_types_raise_value_error(self):
        for bad in ({"start": []}, {"pace": {}}, {"days": float("inf")}, {"days": True}, {"days": 5.9}):
            with self.assertRaises(ValueError, msg=str(bad)):
                self._plan(place_ids=[POKHARA], **bad)

    def test_plan_out_of_season_warns(self):
        plan = self._plan(place_ids=[EVEREST], days=14, month=7)
        self.assertTrue(any("season" in w.lower() for w in plan["warnings"]))

    def test_plan_unknown_ids_warn_not_fail(self):
        plan = self._plan(place_ids=[POKHARA, 999999, POKHARA])
        self.assertEqual(len(plan["route"]), 1)
        self.assertTrue(any("999999" in w for w in plan["warnings"]))

    def test_plan_interests_only_picks_places(self):
        plan = self._plan(interests=["Cultural & Religious Sites"], days=6)
        self.assertGreaterEqual(len(plan["route"]), 1)
        self.assertEqual(len(plan["dailyPlan"]), 6)

    def test_plan_rejects_empty(self):
        with self.assertRaises(ValueError):
            self._plan()

    # ── Treks and range costs ──────────────────────────────────────────────

    def _trek_days(self, plan, tid):
        return [d for d in plan["dailyPlan"]
                if d.get("trek") and d["trek"]["id"] == tid and d["trek"]["stage"]]

    def test_ebc_plan_has_stage_days(self):
        plan = self._plan(place_ids=[EVEREST], days=18, month=10)
        stage_days = self._trek_days(plan, "ebc")
        stages = treks.TREKS["ebc"]["stages"]
        self.assertEqual([d["trek"]["alt"] for d in stage_days], [s["alt"] for s in stages])
        idx = [plan["dailyPlan"].index(d) for d in stage_days]
        self.assertEqual(idx, list(range(idx[0], idx[0] + len(idx))))
        self.assertEqual([d["trek"]["stage"] for d in stage_days], list(range(1, len(stages) + 1)))
        subs = [s for d in plan["dailyPlan"] if d["transfer"] for s in d["transfer"]["legs"]]
        self.assertTrue(any("Manthali" in (s["to"] or "") for s in subs))
        self.assertEqual(len(plan["dailyPlan"]), 18)
        self.assertEqual(plan["treks"][0]["id"], "ebc")
        self.assertEqual(plan["route"][0]["trek"], "ebc")
        self.assertEqual(plan["route"][0]["place_ids"], [EVEREST])

    def test_trek_too_short_names_trek(self):
        with self.assertRaises(ValueError) as ctx:
            self._plan(place_ids=[EVEREST], days=6)
        msg = str(ctx.exception)
        self.assertIn("Everest Base Camp", msg)
        n = int(next(w for w in msg.split() if w.isdigit()))
        self.assertGreaterEqual(n, 14)

    def _min_days(self, **kw):
        try:
            self._plan(days=2, **kw)
        except ValueError as e:
            return int(next(w for w in str(e).split() if w.isdigit()))
        raise AssertionError("expected too-short error")

    def test_relaxed_adds_acclimatisation_only_with_spare_days(self):
        def acc(plan):
            return sum(1 for d in plan["dailyPlan"] if d["kind"] == "acclimatise")
        n = self._min_days(place_ids=[EVEREST])
        self.assertEqual(acc(self._plan(place_ids=[EVEREST], days=n, pace="relaxed")),
                         acc(self._plan(place_ids=[EVEREST], days=n)))
        self.assertEqual(acc(self._plan(place_ids=[EVEREST], days=n + 3, pace="relaxed")),
                         acc(self._plan(place_ids=[EVEREST], days=n + 3)) + 1)

    def test_trek_by_id_without_place(self):
        plan = self._plan(treks=["abc"], days=12)
        self.assertTrue(self._trek_days(plan, "abc"))
        self.assertEqual(len(plan["dailyPlan"]), 12)
        self.assertEqual(plan["inputs"]["treks"], ["abc"])

    def test_unknown_trek_rejected(self):
        with self.assertRaises(ValueError):
            self._plan(treks=["nope"], days=12)

    def test_nepali_on_guided_trek_has_no_guide_cost(self):
        plan = self._plan(treks=["abc"], days=12, group="nepali")
        self.assertEqual(list(plan["costs"]["range"]["guide"]), [0, 0])
        self.assertFalse(any("guide" in w.lower() for w in plan["warnings"]))

    def test_foreign_guide_false_ignored_with_warning(self):
        plan = self._plan(treks=["abc"], days=12, group="foreign", guide=False)
        self.assertGreater(plan["costs"]["range"]["guide"][0], 0)
        self.assertTrue(any("licensed guide" in w for w in plan["warnings"]))

    def test_nepali_can_ask_for_guide_and_porter(self):
        base = self._plan(treks=["abc"], days=12, group="nepali")
        both = self._plan(treks=["abc"], days=12, group="nepali", guide=True, porter=True)
        self.assertGreater(both["costs"]["range"]["guide"][0], base["costs"]["range"]["guide"][0])
        self.assertIn("porter", " ".join(both["costs"]["includes"]).lower())

    def test_costs_are_ranges_with_sources(self):
        plan = self._plan(place_ids=[POKHARA, CHITWAN, EVEREST], days=20)
        c = plan["costs"]
        for k, (lo, hi) in c["range"].items():
            self.assertLessEqual(lo, hi, k)
        self.assertEqual(c["checked"], "2026-12")
        self.assertEqual(c["usd_npr"], reference.USD_NPR)
        self.assertTrue(c["sources"])
        self.assertTrue(all({"id", "title", "url"} <= set(s) for s in c["sources"]))
        self.assertEqual(c["per_person"], pricing.mid(c["range"]["per_person"]))
        self.assertTrue(c["includes"] and c["excludes"])
        for d in plan["dailyPlan"]:
            self.assertEqual(set(d["cost_parts_range"]), {"stay", "food", "local", "transport", "guide"})
            self.assertEqual(d["cost"], pricing.mid(d["cost_range"]))

    def test_stay_no_longer_ranked_by_fake_price(self):
        plan = self._plan(place_ids=[POKHARA, CHITWAN], days=7)
        for d in plan["dailyPlan"]:
            if d["stay"]:
                self.assertNotIn("$", str(d["stay"].get("price", "")))
            if d["eat"]:
                self.assertNotIn("$", str(d["eat"].get("price", "")))

    def test_monsoon_warns_named_road(self):
        plan = self._plan(place_ids=[POKHARA], days=5, month=7)
        self.assertTrue(any("Pokhara" in w and "monsoon" in w.lower() for w in plan["warnings"]))

    def test_trek_teahouse_food_dearer_up_high(self):
        plan = self._plan(place_ids=[EVEREST], days=16)
        days = self._trek_days(plan, "ebc")
        low = next(d for d in days if d["trek"]["alt"] < 3000)
        high = max(days, key=lambda d: d["trek"]["alt"])
        self.assertGreater(high["cost_parts_range"]["food"][0], low["cost_parts_range"]["food"][0])

    def test_two_treks_in_sequence(self):
        plan = self._plan(treks=["abc", "langtang"], days=26)
        ids = [d["trek"]["id"] for d in plan["dailyPlan"] if d.get("trek")]
        first = ids[0]
        switch = ids.index(next(i for i in ids if i != first))
        self.assertTrue(all(i == first for i in ids[:switch]))
        self.assertEqual({p["id"] for p in plan["treks"]}, {"abc", "langtang"})

    def test_flyin_lukla_place_uses_manthali_rule(self):
        sherpa = data.get_place(52)
        self.assertEqual(sherpa["access_type"], "Fly-in")
        self.assertEqual(treks.match([sherpa]), {})
        leg = routing.leg(data.HUBS["kathmandu"], sherpa, 4)
        self.assertIn("Manthali", leg["mode"] + leg["note"])
        leg = routing.leg(data.HUBS["kathmandu"], sherpa, None)
        self.assertIn("Manthali", leg["note"])

    def test_flyin_cost_includes_hub_connection(self):
        plan = self._plan(place_ids=[JOMSOM], days=7, group="foreign", travellers=1)
        first = next(d for d in plan["dailyPlan"] if d["transfer"])
        lo = first["cost_parts_range"]["transport"][0]
        pkr = reference.FLIGHTS[frozenset({"kathmandu", "pokhara"})]["foreign_usd"][0] * reference.USD_NPR
        jom = reference.FLIGHTS[frozenset({"pokhara", "jomsom"})]["foreign_usd"][0] * reference.USD_NPR
        self.assertGreaterEqual(lo, pkr + jom)

    def test_luxury_teahouse_only_on_everest_and_annapurna(self):
        man = self._plan(treks=["manaslu"], days=20, tier="luxury")
        stays = [d["stay"]["name"] for d in man["dailyPlan"] if d.get("trek") and d["stay"]]
        self.assertFalse(any(s.startswith("Luxury") for s in stays))
        self.assertTrue(any("luxury" in w.lower() for w in man["warnings"]))
        ebc = self._plan(place_ids=[EVEREST], days=16, tier="luxury")
        lux = [d for d in ebc["dailyPlan"] if d.get("trek") and d["stay"] and d["stay"]["name"].startswith("Luxury")]
        self.assertTrue(lux)
        self.assertTrue(all(d["trek"]["alt"] < 4000 for d in lux))

    def test_food_and_local_have_their_own_sources(self):
        for zone in reference.FOOD_DAY:
            self.assertIn(reference.FOOD_SOURCE[zone], reference.SOURCES)
            self.assertIn(reference.LOCAL_SOURCE[zone], reference.SOURCES)
        plan = self._plan(place_ids=[POKHARA], days=4)
        ids = {s["id"] for s in plan["costs"]["sources"]}
        self.assertIn(reference.FOOD_SOURCE["city"], ids)

    def test_relaxed_rest_day_goes_to_highest_acclimatisation_village(self):
        n = self._min_days(place_ids=[EVEREST])
        plan = self._plan(place_ids=[EVEREST], days=n + 1, pace="relaxed")
        acc = [d["trek"]["alt"] for d in plan["dailyPlan"] if d["kind"] == "acclimatise"]
        self.assertEqual(acc.count(4410), 2)
        self.assertEqual(acc.count(3440), 1)

    def test_plan_without_month(self):
        plan = self._plan(place_ids=[CHITWAN], month=None, days=3)
        self.assertEqual(len(plan["dailyPlan"]), 3)


class PlanEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
        from app.app import create_app
        cls.client = create_app().test_client()

    def test_plan_endpoint_ok(self):
        r = self.client.post("/api/itineraries/plan", json={"place_ids": [POKHARA], "days": 4})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.get_json()["dailyPlan"]), 4)

    def test_plan_endpoint_400_on_non_object_body(self):
        r = self.client.post("/api/itineraries/plan", json=[1, 2])
        self.assertEqual(r.status_code, 400)

    def test_plan_endpoint_400_on_infinite_days(self):
        r = self.client.post("/api/itineraries/plan", data='{"place_ids": [783], "days": Infinity}',
                             content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_treks_endpoint_lists_curated(self):
        r = self.client.get("/api/itineraries/treks")
        self.assertEqual(r.status_code, 200)
        items = r.get_json()
        self.assertEqual(len(items), 10)
        self.assertTrue(all("id" in i for i in items))

    def test_plan_endpoint_400_on_empty(self):
        r = self.client.post("/api/itineraries/plan", json={"days": 4})
        self.assertEqual(r.status_code, 400)
        self.assertIn("error", r.get_json())


if __name__ == "__main__":
    unittest.main()
