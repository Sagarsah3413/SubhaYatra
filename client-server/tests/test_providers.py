"""Local help directory: providers, contact reveal with referrals, admin verification."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
os.environ["CLERK_AUTH_INSECURE_DEV"] = "1"

from app.app import create_app  # noqa: E402
from app.auth import generate_token  # noqa: E402
from app.database import db  # noqa: E402
from app.models import Itinerary, Provider, Referral  # noqa: E402
from app.routes import providers as providers_route  # noqa: E402

USER = "test-provider-user"


class ProviderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    def setUp(self):
        providers_route.reset_rate_limit()
        with self.app.app_context():
            self.approved = self._add(name="Test Guide Approved", status="approved", verified=True)
            self.pending = self._add(name="Test Guide Pending", status="pending")

    def tearDown(self):
        with self.app.app_context():
            Itinerary.query.filter_by(clerk_id=USER).delete()
            ids = [p.id for p in Provider.query.filter(Provider.name.like("Test %")).all()]
            if ids:
                Referral.query.filter(Referral.provider_id.in_(ids)).delete(synchronize_session=False)
                Provider.query.filter(Provider.id.in_(ids)).delete(synchronize_session=False)
            db.session.commit()

    def _add(self, **kw):
        p = Provider(**{"name": "Test X", "kind": "guide", "districts": "kaski,solukhumbu",
                        "languages": "English, Nepali", "licence_no": "NTB-123", "phone": "+977-9800000000",
                        "email": "guide@example.test", "status": "approved", **kw})
        db.session.add(p)
        db.session.commit()
        return p.id

    def _list(self, query=""):
        r = self.client.get(f"/api/providers{query}")
        self.assertEqual(r.status_code, 200)
        return [p for p in r.get_json()["providers"] if p["name"].startswith("Test ")]

    def test_list_hides_contacts_and_pending(self):
        rows = self._list()
        self.assertEqual([p["name"] for p in rows], ["Test Guide Approved"])
        for field in ("phone", "email", "website", "clerk_id", "licence_no"):
            self.assertNotIn(field, rows[0])
        self.assertTrue(rows[0]["verified"])
        self.assertTrue(rows[0]["has_licence"])

    def test_list_filters_by_district_and_kind(self):
        self.assertEqual(len(self._list("?district=kaski&kind=guide")), 1)
        self.assertEqual(len(self._list("?district=jumla")), 0)
        self.assertEqual(len(self._list("?kind=porter")), 0)
        self.assertEqual(self.client.get("/api/providers?kind=wizard").status_code, 400)

    def test_samples_hidden_in_production(self):
        with self.app.app_context():
            self._add(name="Test Sample Agency", kind="agency", is_sample=True)
        self.assertEqual(len(self._list("?kind=agency")), 1)
        old = os.environ.get("FLASK_ENV")
        os.environ["FLASK_ENV"] = "production"
        try:
            self.assertEqual(len(self._list("?kind=agency")), 0)
        finally:
            if old is None:
                os.environ.pop("FLASK_ENV")
            else:
                os.environ["FLASK_ENV"] = old

    def test_apply_requires_login(self):
        body = {"name": "Test Applicant", "kind": "porter", "districts": ["solukhumbu"], "phone": "+977-9811111111"}
        self.assertEqual(self.client.post("/api/providers", json=body).status_code, 401)
        r = self.client.post("/api/providers", json=body, headers={"X-Clerk-User-Id": USER})
        self.assertEqual(r.status_code, 201)
        created = r.get_json()
        self.assertEqual(created["status"], "pending")
        self.assertFalse(created["verified"])
        self.assertNotIn("Test Applicant", [p["name"] for p in self._list()])

    def test_apply_validates(self):
        for bad in ({}, {"name": "Test A", "kind": "wizard", "districts": ["kaski"], "phone": "1"},
                    {"name": "Test A", "kind": "guide", "districts": [], "phone": "+977-98"},
                    {"name": "Test A", "kind": "guide", "districts": ["kaski"]},
                    {"name": "Test A", "kind": "guide", "districts": ["kaski"], "phone": "x", "verified": True}):
            r = self.client.post("/api/providers", json=bad, headers={"X-Clerk-User-Id": USER})
            self.assertEqual(r.status_code, 400, bad)

    def test_apply_cannot_self_verify(self):
        body = {"name": "Test Sneaky", "kind": "guide", "districts": ["kaski"], "phone": "+977-9822222222",
                "status": "approved"}
        r = self.client.post("/api/providers", json=body, headers={"X-Clerk-User-Id": USER})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.get_json()["status"], "pending")

    def _trip(self, token="tok-abc"):
        with self.app.app_context():
            db.session.add(Itinerary(clerk_id=USER, title="Test trip", share_token=token))
            db.session.commit()

    def test_contact_records_referral_once_per_day(self):
        self._trip()
        url = f"/api/providers/{self.approved}/contact"
        r1 = self.client.post(url, json={"trip_token": "tok-abc"})
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.get_json()["phone"], "+977-9800000000")
        self.assertEqual(self.client.post(url, json={"trip_token": "tok-abc"}).status_code, 200)
        self.assertEqual(self.client.post(url, json={}).status_code, 200)
        with self.app.app_context():
            refs = Referral.query.filter_by(provider_id=self.approved).all()
            self.assertEqual(sorted(r.trip_token for r in refs), ["", "tok-abc"])
            self.assertTrue(all(len(r.ip_hash) == 64 for r in refs))

    def test_unknown_trip_token_is_not_recorded(self):
        url = f"/api/providers/{self.approved}/contact"
        for i in range(3):
            self.assertEqual(self.client.post(url, json={"trip_token": f"made-up-{i}"}).status_code, 200)
        with self.app.app_context():
            refs = Referral.query.filter_by(provider_id=self.approved).all()
            self.assertEqual([r.trip_token for r in refs], [""])

    def test_forged_forwarded_for_does_not_dodge_rate_limit(self):
        # Behind one proxy the real client IP is the right-most X-Forwarded-For entry.
        url = f"/api/providers/{self.approved}/contact"
        codes = [self.client.post(url, json={}, headers={"X-Forwarded-For": f"10.0.0.{i}, 203.0.113.5"}).status_code
                 for i in range(21)]
        self.assertEqual(codes[20], 429)

    def test_contact_pending_provider_404(self):
        self.assertEqual(self.client.post(f"/api/providers/{self.pending}/contact", json={}).status_code, 404)

    def test_contact_rate_limited_after_20_per_hour(self):
        url = f"/api/providers/{self.approved}/contact"
        codes = [self.client.post(url, json={}).status_code for _ in range(21)]
        self.assertEqual(codes[:20], [200] * 20)
        self.assertEqual(codes[20], 429)

    def test_only_admin_can_verify(self):
        url = f"/api/admin/providers/{self.pending}"
        body = {"status": "approved", "verified": True}
        self.assertEqual(self.client.patch(url, json=body).status_code, 401)
        self.assertEqual(self.client.patch(url, json=body, headers={"X-Clerk-User-Id": USER}).status_code, 401)
        user_tok = generate_token(1, "someone", role="user")
        self.assertEqual(self.client.patch(url, json=body, headers={"Authorization": f"Bearer {user_tok}"}).status_code, 403)
        admin_tok = generate_token(1, "admin", role="admin")
        r = self.client.patch(url, json=body, headers={"Authorization": f"Bearer {admin_tok}"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["status"], "approved")
        self.assertIn("Test Guide Pending", [p["name"] for p in self._list()])
        bad = self.client.patch(url, json={"status": "maybe"}, headers={"Authorization": f"Bearer {admin_tok}"})
        self.assertEqual(bad.status_code, 400)

    def test_admin_lists_pending(self):
        admin_tok = generate_token(1, "admin", role="admin")
        r = self.client.get("/api/admin/providers?status=pending", headers={"Authorization": f"Bearer {admin_tok}"})
        self.assertEqual(r.status_code, 200)
        names = [p["name"] for p in r.get_json()["providers"]]
        self.assertIn("Test Guide Pending", names)
        self.assertIn("phone", r.get_json()["providers"][0])
