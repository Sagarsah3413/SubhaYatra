"""Saved-trip watch: email the owner once per new blocking alert, for trips starting soon."""

import json
import os
import sys
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from app.app import create_app  # noqa: E402
from app.conditions import watch  # noqa: E402
from app.conditions.models import AlertNotice, RoadAlert  # noqa: E402
from app.database import db  # noqa: E402
from app.models import Itinerary, User  # noqa: E402

CLERK = "test-watch-user"
NOW = datetime.utcnow().replace(microsecond=0)
PLAN = {"title": "Pokhara", "start": {"name": "Kathmandu", "lat": 27.7172, "lon": 85.3240}, "dailyPlan": [
    {"day": 1, "place": {"name": "Phewa Lake", "lat": 28.2153, "lon": 83.9456},
     "transfer": {"from": "Kathmandu", "to": "Phewa Lake", "mode": "tourist bus", "hours": 7,
                  "alt_mode": "flight", "alt_hours": 0.5}}]}


class WatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()

    def setUp(self):
        self.sent = []
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.session.add(User(clerk_id=CLERK, email="watch-test@example.test", name="Test"))
        db.session.commit()

    def tearDown(self):
        db.session.rollback()
        ids = [i.id for i in Itinerary.query.filter_by(clerk_id=CLERK).all()]
        if ids:
            AlertNotice.query.filter(AlertNotice.itinerary_id.in_(ids)).delete(synchronize_session=False)
        Itinerary.query.filter_by(clerk_id=CLERK).delete()
        RoadAlert.query.filter(RoadAlert.content_hash.like("test-watch-%")).delete(synchronize_session=False)
        User.query.filter_by(clerk_id=CLERK).delete()
        db.session.commit()
        self.ctx.pop()

    def fake_send(self, to, subject, body):
        self.sent.append((to, subject, body))
        return True

    def _trip(self, days_ahead):
        it = Itinerary(clerk_id=CLERK, title="Pokhara trip", plan_json=json.dumps(PLAN), share_token=f"tok{days_ahead}xxxxxxxxxxxxxxx",
                       start_date=NOW + timedelta(days=days_ahead))
        db.session.add(it)
        db.session.commit()
        return it

    def _alert(self, status="blocked", conf=0.9, tag="a"):
        a = RoadAlert(source="news", url="https://example.test/" + tag, published_at=NOW - timedelta(hours=1),
                      status=status, highway="prithvi", section="Krishnabhir", lat=27.81, lon=84.805,
                      confidence=conf, sentence="The Prithvi Highway is blocked at Krishnabhir.",
                      content_hash="test-watch-" + tag, expires_at=NOW + timedelta(hours=48))
        db.session.add(a)
        db.session.commit()
        return a

    def test_notifies_once_per_alert(self):
        self._trip(3)
        self._alert(tag="one")
        self.assertEqual(watch.notify(NOW, send=self.fake_send), 1)
        to, subject, body = self.sent[0]
        self.assertEqual(to, "watch-test@example.test")
        self.assertIn("blocked", subject.lower())
        self.assertIn("Krishnabhir", body)
        self.assertIn("/trip/tok3", body)
        self.assertEqual(watch.notify(NOW, send=self.fake_send), 0)
        self._alert(tag="two")
        self.assertEqual(watch.notify(NOW, send=self.fake_send), 1)

    def test_ignores_trips_starting_later_than_7_days(self):
        self._trip(10)
        self._alert(tag="later")
        self.assertEqual(watch.notify(NOW, send=self.fake_send), 0)

    def test_ignores_trips_already_over(self):
        self._trip(-5)
        self._alert(tag="past")
        self.assertEqual(watch.notify(NOW, send=self.fake_send), 0)

    def test_no_email_for_caution(self):
        self._trip(2)
        self._alert(status="one_way", tag="oneway")
        self._alert(conf=0.4, tag="unconfirmed")
        self.assertEqual(watch.notify(NOW, send=self.fake_send), 0)

    def test_failed_send_is_retried_next_run(self):
        self._trip(2)
        self._alert(tag="retry")
        self.assertEqual(watch.notify(NOW, send=lambda *a: False), 0)
        self.assertEqual(watch.notify(NOW, send=self.fake_send), 1)
