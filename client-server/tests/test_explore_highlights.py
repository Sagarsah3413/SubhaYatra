"""
Tests for the home-page highlights endpoint (GET /api/places/explore/highlights).

Run from client-server/:
    python -m unittest tests.test_explore_highlights -v
"""

import os
import sys
import unittest
from urllib.parse import quote

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from app.app import create_app       # noqa: E402
from app import facets               # noqa: E402


class ExploreHighlightsTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = create_app()
        app.config.update(TESTING=True)
        cls.client = app.test_client()
        cls.has_data = len(facets.all_facets()) > 0

    def test_picks_are_in_season_and_one_per_province(self):
        if not self.has_data:
            self.skipTest("no facets dataset")
        r = self.client.get('/api/places/explore/highlights?month=10')
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertEqual(body['month'], 10)
        self.assertLessEqual(len(body['picks']), 5)
        provinces = [p['province'] for p in body['picks']]
        self.assertEqual(len(provinces), len(set(provinces)))
        for p in body['picks']:
            self.assertIn(10, p['season_months'])

    def test_access_counts_match_explore_totals(self):
        if not self.has_data:
            self.skipTest("no facets dataset")
        body = self.client.get('/api/places/explore/highlights?month=7').get_json()
        self.assertEqual(set(body['access_counts']), {'Road', 'Road+Hike', 'Trek', 'Fly-in'})
        for access, n in body['access_counts'].items():
            total = self.client.get(
                f'/api/places/explore?month=7&access={quote(access)}&limit=1').get_json()['total']
            self.assertEqual(n, total)
        self.assertEqual(
            body['total'],
            self.client.get('/api/places/explore?month=7&limit=1').get_json()['total'])

    def test_feature_slot_prefers_high_res_photo(self):
        if not self.has_data:
            self.skipTest("no facets dataset")
        for month in (1, 4, 7, 10):
            picks = self.client.get(f'/api/places/explore/highlights?month={month}').get_json()['picks']
            if any(p['web_image'] for p in picks):
                self.assertTrue(picks[0]['web_image'], month)

    def test_every_pick_has_a_photo(self):
        if not self.has_data:
            self.skipTest("no facets dataset")
        for month in range(1, 13):
            for p in self.client.get(f'/api/places/explore/highlights?month={month}').get_json()['picks']:
                self.assertTrue(p['image_path'], (month, p['name']))

    def test_rejects_bad_month_and_count(self):
        for q in ('', 'month=0', 'month=13', 'month=abc', 'month=5&count=9'):
            r = self.client.get(f'/api/places/explore/highlights?{q}')
            self.assertEqual(r.status_code, 400, q)


if __name__ == '__main__':
    unittest.main()
