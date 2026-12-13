"""
Tests for GET /api/places/<id>/similar (rule-based related destinations).

Run from client-server/:
    python -m unittest tests.test_similar_places -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from app.app import create_app  # noqa: E402
from app.models import Place  # noqa: E402


class SimilarPlacesTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(TESTING=True)
        cls.client = cls.app.test_client()
        with cls.app.app_context():
            first = Place.query.filter(Place.status == "approved",
                                       Place.province.isnot(None)).first()
            cls.place_id = first.id if first else None

    def test_unknown_place_404(self):
        self.assertEqual(self.client.get("/api/places/99999999/similar").status_code, 404)

    def test_returns_related_places_excluding_self(self):
        if self.place_id is None:
            self.skipTest("no seeded places")
        resp = self.client.get(f"/api/places/{self.place_id}/similar?limit=4")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertTrue(body["success"])
        ids = [p["id"] for p in body["similar_places"]]
        self.assertLessEqual(len(ids), 4)
        self.assertNotIn(self.place_id, ids)
        self.assertEqual(len(ids), len(set(ids)))
        for p in body["similar_places"]:
            self.assertIn(p["match_reason"], {"same_location", "same_province", "same_type"})
            if p["image"]:
                self.assertTrue(p["image"].startswith(("/api/images/destinations/", "/api/images/web/", "http")))

    def test_limit_is_clamped(self):
        if self.place_id is None:
            self.skipTest("no seeded places")
        body = self.client.get(f"/api/places/{self.place_id}/similar?limit=500").get_json()
        self.assertLessEqual(body["count"], 12)


if __name__ == "__main__":
    unittest.main()
