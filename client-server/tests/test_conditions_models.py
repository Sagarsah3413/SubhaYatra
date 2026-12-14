"""
Tests for the live-conditions tables (app/conditions/models.py).

Run from client-server/:
    python -m unittest tests.test_conditions_models -v
"""

import os
import sys
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from sqlalchemy.exc import IntegrityError  # noqa: E402

from app.app import create_app  # noqa: E402
from app.database import db  # noqa: E402
from app.models import Itinerary  # noqa: E402
from app.conditions.models import RoadAlert  # noqa: E402

HASH = "test-hash-" + "x" * 30


class ConditionModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()

    def tearDown(self):
        with self.app.app_context():
            db.session.rollback()
            RoadAlert.query.filter(RoadAlert.content_hash.like("test-hash-%")).delete(synchronize_session=False)
            db.session.commit()

    def _alert(self):
        now = datetime.utcnow()
        return RoadAlert(source="news", url="https://example.test/a", published_at=now,
                         status="blocked", highway="prithvi", section="Krishnabhir",
                         lat=27.8, lon=84.8, confidence=0.9, sentence="Blocked at Krishnabhir.",
                         content_hash=HASH, expires_at=now + timedelta(hours=48))

    def test_alert_hash_unique(self):
        with self.app.app_context():
            db.session.add(self._alert())
            db.session.commit()
            db.session.add(self._alert())
            with self.assertRaises(IntegrityError):
                db.session.commit()

    def test_itinerary_has_share_token_and_plan_columns(self):
        cols = Itinerary.__table__.columns
        self.assertIn("share_token", cols)
        self.assertIn("plan_json", cols)
        self.assertTrue(cols["share_token"].unique)


if __name__ == "__main__":
    unittest.main()
