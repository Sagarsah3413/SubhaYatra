"""
Clerk session-token verification tests (app/auth.py).

Signs RS256 tokens with a throwaway key and stubs the JWKS client, so no
network access is needed. Proves that a forged `X-Clerk-User-Id` header is
rejected and that only the verified `sub` claim is trusted.

Run from client-server/:
    python -m unittest tests.test_clerk_auth -v
"""

import os
import sys
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

import jwt  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402

from app import auth  # noqa: E402
from app.app import create_app  # noqa: E402

ISSUER = "https://example-test.clerk.accounts.dev"
_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class _FakeSigningKey:
    key = _KEY.public_key()


class _FakeJWKS:
    def get_signing_key_from_jwt(self, _token):
        return _FakeSigningKey()


def _token(sub="user_real", iss=ISSUER, exp_offset=300, key=_KEY):
    now = int(time.time())
    return jwt.encode({"sub": sub, "iss": iss, "iat": now, "exp": now + exp_offset},
                      key, algorithm="RS256")


@patch.dict(os.environ, {"CLERK_ISSUER": ISSUER, "CLERK_AUTH_INSECURE_DEV": "0"})
@patch.object(auth, "_clerk_jwks_client", lambda: _FakeJWKS())
class ClerkAuthTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(TESTING=True)
        cls.client = cls.app.test_client()

    def test_forged_header_without_token_is_rejected(self):
        resp = self.client.get("/api/itineraries", headers={"X-Clerk-User-Id": "user_victim"})
        self.assertEqual(resp.status_code, 401)

    def test_valid_token_is_accepted(self):
        resp = self.client.get("/api/itineraries",
                               headers={"Authorization": f"Bearer {_token()}"})
        self.assertEqual(resp.status_code, 200)

    def test_header_cannot_override_token_subject(self):
        with self.app.test_request_context(headers={
            "Authorization": f"Bearer {_token(sub='user_real')}",
            "X-Clerk-User-Id": "user_victim",
        }):
            self.assertEqual(auth.get_verified_clerk_id(), "user_real")

    def test_expired_token_is_rejected(self):
        with self.app.test_request_context(headers={
                "Authorization": f"Bearer {_token(exp_offset=-3600)}"}):
            self.assertIsNone(auth.get_verified_clerk_id())

    def test_wrong_issuer_is_rejected(self):
        with self.app.test_request_context(headers={
                "Authorization": f"Bearer {_token(iss='https://evil.example')}"}):
            self.assertIsNone(auth.get_verified_clerk_id())

    def test_token_signed_with_other_key_is_rejected(self):
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        with self.app.test_request_context(headers={
                "Authorization": f"Bearer {_token(key=other)}"}):
            self.assertIsNone(auth.get_verified_clerk_id())

    def test_wishlist_of_other_user_is_forbidden(self):
        resp = self.client.get("/api/wishlist/user_victim",
                               headers={"Authorization": f"Bearer {_token()}"})
        self.assertEqual(resp.status_code, 403)


class IssuerFromPublishableKeyTestCase(unittest.TestCase):
    def test_issuer_decoded_from_publishable_key(self):
        import base64
        pk = "pk_test_" + base64.b64encode(b"example-test.clerk.accounts.dev$").decode()
        with patch.dict(os.environ, {"CLERK_PUBLISHABLE_KEY": pk}, clear=False):
            os.environ.pop("CLERK_ISSUER", None)
            self.assertEqual(auth._clerk_issuer(), ISSUER)


class JwtSecretRequiredTestCase(unittest.TestCase):
    def test_missing_secret_refuses_import(self):
        import importlib
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                importlib.reload(auth)
        importlib.reload(auth)  # restore with the real environment


if __name__ == "__main__":
    unittest.main()
