"""GET /api/places/<id> carries typical price ranges for the area, not
per-venue prices. Run from client-server/:
    python -m unittest tests.test_typical_prices -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from app.app import create_app  # noqa: E402
from app.models import Place  # noqa: E402


class TypicalPricesTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(TESTING=True)
        cls.client = cls.app.test_client()
        with cls.app.app_context():
            first = Place.query.first()
            cls.place_id = first.id if first else None

    def test_place_detail_has_typical_prices(self):
        if self.place_id is None:
            self.skipTest("no seeded places")
        body = self.client.get(f"/api/places/{self.place_id}").get_json()
        tp = body["typical_prices"]
        lo, hi = tp["stay_night"]
        self.assertLessEqual(lo, hi)
        self.assertGreater(lo, 0)
        m_lo, m_hi = tp["meal"]
        self.assertLessEqual(m_lo, m_hi)
        self.assertEqual(tp["checked"], "2026-12")
        self.assertIn("url", tp["source"])


if __name__ == "__main__":
    unittest.main()
