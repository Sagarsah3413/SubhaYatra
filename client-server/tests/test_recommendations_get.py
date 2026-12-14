"""
Tests for the recommendation read endpoints:
  GET /api/recommendations/<id>        owner only
  GET /api/recommendations/user/<id>   owner only
  GET /api/recommendations/stats       public, aggregate counts only

Records are created under test-only clerk ids and removed in tearDown.

Run from client-server/:
    python -m unittest tests.test_recommendations_get -v
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
os.environ["CLERK_AUTH_INSECURE_DEV"] = "1"

from app.app import create_app              # noqa: E402
from app.database import db                 # noqa: E402
from app.models import Place, Recommendation  # noqa: E402

USER_A = "test-rec-user-a"
USER_B = "test-rec-user-b"


class RecommendationReadTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(TESTING=True)
        cls.client = cls.app.test_client()

    def setUp(self):
        with self.app.app_context():
            place_ids = [p.id for p in Place.query.limit(2).all()]
            rec = Recommendation(
                clerk_id=USER_A, user_name="Test A", age=30, phone="9800000000",
                travellers=2, trip_duration="5 days", trip_type="Trekking",
                recommended_places=json.dumps(place_ids),
            )
            db.session.add(rec)
            db.session.commit()
            self.rec_id = rec.id
            self.place_ids = place_ids

    def tearDown(self):
        with self.app.app_context():
            Recommendation.query.filter(Recommendation.clerk_id.in_([USER_A, USER_B])).delete()
            db.session.commit()

    def test_owner_reads_one_recommendation(self):
        r = self.client.get(f"/api/recommendations/{self.rec_id}", headers={"X-Clerk-User-Id": USER_A})
        self.assertEqual(r.status_code, 200, r.get_json())
        rec = r.get_json()["recommendation"]
        self.assertEqual(rec["id"], self.rec_id)
        self.assertEqual(rec["trip_type"], "Trekking")
        self.assertEqual(sorted(p["id"] for p in rec["recommended_places"]), sorted(self.place_ids))
        self.assertNotIn("phone", rec)

    def test_other_users_and_anonymous_cannot_read_it(self):
        self.assertEqual(self.client.get(f"/api/recommendations/{self.rec_id}").status_code, 401)
        r = self.client.get(f"/api/recommendations/{self.rec_id}", headers={"X-Clerk-User-Id": USER_B})
        self.assertEqual(r.status_code, 404)

    def test_missing_recommendation_is_404(self):
        r = self.client.get("/api/recommendations/999999999", headers={"X-Clerk-User-Id": USER_A})
        self.assertEqual(r.status_code, 404)

    def test_owner_lists_their_recommendations(self):
        r = self.client.get(f"/api/recommendations/user/{USER_A}", headers={"X-Clerk-User-Id": USER_A})
        self.assertEqual(r.status_code, 200, r.get_json())
        body = r.get_json()
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["recommendations"][0]["id"], self.rec_id)

    def test_cannot_list_someone_elses(self):
        r = self.client.get(f"/api/recommendations/user/{USER_A}", headers={"X-Clerk-User-Id": USER_B})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.client.get(f"/api/recommendations/user/{USER_A}").status_code, 401)

    def test_stats_are_public_aggregates(self):
        r = self.client.get("/api/recommendations/stats")
        self.assertEqual(r.status_code, 200, r.get_json())
        stats = r.get_json()["stats"]
        self.assertGreaterEqual(stats["total_recommendations"], 1)
        self.assertIn("Trekking", [t["type"] for t in stats["popular_trip_types"]])


if __name__ == "__main__":
    unittest.main()
