"""Trip pack: shareable /trip/<token> page data, packing list and share tokens."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
os.environ["CLERK_AUTH_INSECURE_DEV"] = "1"

from app.app import create_app  # noqa: E402
from app.conditions import pack  # noqa: E402
from app.database import db  # noqa: E402
from app.models import Itinerary  # noqa: E402
from app.planner.engine import build_plan  # noqa: E402

OWNER = "test-pack-owner"
OTHER = "test-pack-other"


class PackingTests(unittest.TestCase):
    def test_packing_list_has_down_jacket_above_3000m_and_rain_gear_in_monsoon(self):
        everest_july = build_plan({"days": 14, "month": 7, "start": "kathmandu", "place_ids": [1]})
        items = " ".join(pack.packing_list(everest_july)).lower()
        self.assertIn("down jacket", items)
        self.assertIn("rain", items)
        self.assertIn("leech", items)

    def test_city_trip_in_autumn_has_no_down_jacket_or_leech_socks(self):
        chitwan_nov = build_plan({"days": 4, "month": 11, "start": "kathmandu", "place_ids": [462]})
        items = " ".join(pack.packing_list(chitwan_nov)).lower()
        self.assertNotIn("down jacket", items)
        self.assertNotIn("leech", items)
        self.assertIn("passport", items)

    def test_cash_note_mentions_npr_and_atms(self):
        p = build_plan({"days": 14, "month": 10, "start": "kathmandu", "place_ids": [1]})
        note = pack.cash_note(p)
        self.assertIn("NPR", note)
        self.assertIn("ATM", note)

    def test_emergency_numbers(self):
        numbers = {e["number"] for e in pack.EMERGENCY}
        self.assertTrue({"1144", "100", "102"} <= numbers)


class TripPackRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()
        cls.plan = build_plan({"days": 5, "month": 11, "start": "kathmandu", "place_ids": [462]})

    def tearDown(self):
        with self.app.app_context():
            for it in Itinerary.query.filter(Itinerary.clerk_id.in_([OWNER, OTHER])).all():
                db.session.delete(it)
            db.session.commit()

    def _create(self, **extra):
        body = {"title": "Chitwan", "plan_json": self.plan, "start_date": "2026-12-20"}
        body.update(extra)
        r = self.client.post("/api/itineraries", json=body, headers={"X-Clerk-User-Id": OWNER})
        self.assertEqual(r.status_code, 201, r.get_json())
        return r.get_json()

    def test_pack_by_token(self):
        created = self._create()
        token = created["share_token"]
        self.assertGreaterEqual(len(token), 20)
        r = self.client.get(f"/api/trips/{token}")
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        for key in ("title", "plan", "permits", "packing", "cash_note", "emergency", "conditions"):
            self.assertIn(key, body)
        self.assertEqual(body["plan"]["title"], self.plan["title"])
        self.assertIn(body["conditions"]["verdict"], {"clear", "caution", "blocked"})
        self.assertNotIn("clerk_id", body)

    def test_unknown_token_404(self):
        self.assertEqual(self.client.get("/api/trips/not-a-real-token-123456").status_code, 404)
        self.assertEqual(self.client.get("/api/trips/x").status_code, 404)

    def test_trip_without_plan_has_no_pack(self):
        r = self.client.post("/api/itineraries", json={"title": "Bare"}, headers={"X-Clerk-User-Id": OWNER})
        token = r.get_json()["share_token"]
        self.assertEqual(self.client.get(f"/api/trips/{token}").status_code, 404)

    def test_token_not_in_public_itinerary_dict(self):
        created = self._create(is_public=True)
        r = self.client.get(f"/api/itineraries/{created['id']}", headers={"X-Clerk-User-Id": OTHER})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("share_token", r.get_json())
        anon = self.client.get(f"/api/itineraries/{created['id']}")
        self.assertNotIn("share_token", anon.get_json())
        mine = self.client.get(f"/api/itineraries/{created['id']}", headers={"X-Clerk-User-Id": OWNER})
        self.assertEqual(mine.get_json()["share_token"], created["share_token"])

    def test_owner_regenerates_token_and_old_one_dies(self):
        created = self._create()
        old = created["share_token"]
        r = self.client.post(f"/api/itineraries/{created['id']}/share-token", headers={"X-Clerk-User-Id": OTHER})
        self.assertEqual(r.status_code, 403)
        r = self.client.post(f"/api/itineraries/{created['id']}/share-token", headers={"X-Clerk-User-Id": OWNER})
        self.assertEqual(r.status_code, 200)
        new = r.get_json()["share_token"]
        self.assertNotEqual(new, old)
        self.assertEqual(self.client.get(f"/api/trips/{old}").status_code, 404)
        self.assertEqual(self.client.get(f"/api/trips/{new}").status_code, 200)

    def test_plan_json_validation(self):
        for bad in ("text", [1, 2], {"dailyPlan": "x"}):
            r = self.client.post("/api/itineraries", json={"title": "B", "plan_json": bad},
                                 headers={"X-Clerk-User-Id": OWNER})
            self.assertEqual(r.status_code, 400, bad)

    def test_update_sets_plan_json(self):
        r = self.client.post("/api/itineraries", json={"title": "Later"}, headers={"X-Clerk-User-Id": OWNER})
        created = r.get_json()
        r = self.client.put(f"/api/itineraries/{created['id']}", json={"plan_json": self.plan},
                            headers={"X-Clerk-User-Id": OWNER})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(f"/api/trips/{created['share_token']}").status_code, 200)


class TrekPackTests(unittest.TestCase):
    def test_trek_days_count_as_remote(self):
        p = build_plan({"days": 16, "month": 10, "start": "kathmandu", "place_ids": [1]})
        trek_days = sum(1 for d in p["dailyPlan"] if d.get("trek"))
        self.assertEqual(pack._remote_days(p), trek_days)
