"""
Tests for app/web_images.py and the /api/images/web/ route.

Run from client-server/:
    python -m unittest tests.test_web_images -v
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from app import web_images           # noqa: E402
from app.app import create_app       # noqa: E402

REMOTE = "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/X.jpg/1280px-X.jpg"


class WebImagesTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._orig = web_images.LOCAL_DIR
        web_images.LOCAL_DIR = self.tmp.name

    def tearDown(self):
        web_images.LOCAL_DIR = self._orig
        self.tmp.cleanup()

    def test_remote_fallback_uses_standard_widths(self):
        out = web_images._public("7", {"remote_url": REMOTE, "license": "CC BY 4.0"})
        self.assertEqual(out["url"], REMOTE)
        self.assertIn("/500px-", out["card_url"])

    def test_legacy_entry_with_nonstandard_width_is_snapped(self):
        legacy = {"url": REMOTE.replace("1280px", "1600px")}
        self.assertIn("/1920px-", web_images._public("7", legacy)["url"])

    def test_local_copies_win_when_present(self):
        for suffix in ("l", "c"):
            open(os.path.join(self.tmp.name, f"7-{suffix}.webp"), "wb").close()
        out = web_images._public("7", {"remote_url": REMOTE})
        self.assertEqual(out["url"], "/api/images/web/7-l.webp")
        self.assertEqual(out["card_url"], "/api/images/web/7-c.webp")


class WebImageRouteTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = create_app()
        app.config.update(TESTING=True)
        cls.client = app.test_client()

    def test_missing_file_is_404(self):
        self.assertEqual(self.client.get('/api/images/web/does-not-exist.webp').status_code, 404)

    def test_path_traversal_is_rejected(self):
        self.assertIn(self.client.get('/api/images/web/../../tourism.db').status_code, (400, 404))

    def test_existing_file_is_cached(self):
        folder = os.path.join(os.path.dirname(web_images._PATH), os.pardir, "web_images")
        files = [f for f in os.listdir(folder)] if os.path.isdir(folder) else []
        if not files:
            self.skipTest("no local web images generated")
        r = self.client.get(f'/api/images/web/{files[0]}')
        self.assertEqual(r.status_code, 200)
        self.assertIn("max-age=604800", r.headers.get("Cache-Control", ""))
        r.close()


class MapFilterTestCase(unittest.TestCase):
    """The fetcher must not map an administrative or locator map as a place photo."""

    def test_maps_are_rejected(self):
        sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "maintenance")))
        from fetch_web_images import is_map
        self.assertTrue(is_map("File:NepalNawalparasiDistrictmap.png", ""))
        self.assertTrue(is_map("File:Rara Lake map.jpg", ""))
        self.assertTrue(is_map("File:Namkha Rural Municipality.jpg", "Maps of Namkha Rural Municipality|Humla District"))
        self.assertFalse(is_map("File:Pokhara.jpg", "Pokhara|Lakes of Nepal"))
        self.assertFalse(is_map("File:Lamapur temple.jpg", ""))


if __name__ == '__main__':
    unittest.main()
