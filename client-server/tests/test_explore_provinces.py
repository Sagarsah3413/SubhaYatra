"""
Tests for the province guide endpoint (GET /api/places/explore/provinces).

Run from client-server/:
    python -m unittest tests.test_explore_provinces -v
"""

import os
import sys
import unittest
from urllib.parse import quote

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from app.app import create_app       # noqa: E402
from app import facets               # noqa: E402


class ExploreProvincesTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = create_app()
        app.config.update(TESTING=True)
        cls.client = app.test_client()
        cls.has_data = len(facets.all_facets()) > 0

    def test_seven_provinces_in_fixed_order(self):
        r = self.client.get('/api/places/explore/provinces')
        self.assertEqual(r.status_code, 200)
        names = [p['province'] for p in r.get_json()['provinces']]
        self.assertEqual(names, ['Koshi', 'Madhesh', 'Bagmati', 'Gandaki', 'Lumbini', 'Karnali', 'Sudurpashchim'])

    def test_counts_match_the_explorer(self):
        if not self.has_data:
            self.skipTest("no facets dataset")
        provinces = self.client.get('/api/places/explore/provinces').get_json()['provinces']
        options = self.client.get('/api/places/explore/options').get_json()
        for p in provinces:
            self.assertEqual(p['total'], options['provinces'][p['province']], p['province'])
            self.assertEqual(len(p['month_counts']), 12)
            # Spot-check one month and one access type against the Explorer's own totals.
            oct_total = self.client.get(
                f"/api/places/explore?province={p['province']}&month=10&limit=1").get_json()['total']
            self.assertEqual(p['month_counts'][9], oct_total, p['province'])
            road_total = self.client.get(
                f"/api/places/explore?province={p['province']}&access={quote('Road+Hike')}&limit=1").get_json()['total']
            self.assertEqual(p['access_counts']['Road+Hike'], road_total, p['province'])

    def test_top_places_belong_to_their_province(self):
        if not self.has_data:
            self.skipTest("no facets dataset")
        for p in self.client.get('/api/places/explore/provinces?top=3').get_json()['provinces']:
            self.assertLessEqual(len(p['places']), 3)
            for place in p['places']:
                self.assertEqual(place['province'], p['province'])

    def test_rejects_bad_top(self):
        for q in ('top=0', 'top=13', 'top=abc'):
            self.assertEqual(self.client.get(f'/api/places/explore/provinces?{q}').status_code, 400, q)


if __name__ == '__main__':
    unittest.main()
