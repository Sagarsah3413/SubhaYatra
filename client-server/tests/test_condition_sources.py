"""
Tests for the live-condition source adapters, against recorded fixtures only
(no network). Run from client-server/:
    python -m unittest tests.test_condition_sources -v
"""

import json
import os
import sys
import unittest
import unittest.mock
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.conditions.sources import bipad, news, weather  # noqa: E402

FX = os.path.join(os.path.dirname(__file__), "fixtures")


def fixture(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


class BipadTests(unittest.TestCase):
    def test_parse_swaps_geojson_lon_lat(self):
        raw = json.loads(fixture("bipad_incidents.json"))
        items = bipad.parse(raw)
        self.assertEqual(len(items), len(raw["results"]))
        first, src = items[0], raw["results"][0]
        self.assertEqual(first["lat"], src["point"]["coordinates"][1])
        self.assertEqual(first["lon"], src["point"]["coordinates"][0])
        self.assertEqual(first["hazard"], "landslide")
        self.assertIsInstance(first["published_at"], datetime)
        self.assertTrue(first["url"].startswith("https://bipadportal.gov.np"))

    def test_parse_skips_incidents_without_point(self):
        self.assertEqual(bipad.parse({"results": [{"id": 1, "point": None, "incidentOn": "2026-12-13T00:00:00+05:45"}]}), [])


class FakeResponse:
    def __init__(self, text):
        self.text = text


class NewsFetchTests(unittest.TestCase):
    """One listing per source; a broken article is skipped, a changed listing is an error."""

    def _get(self, broken=()):
        listing, page = fixture("ht_nepal.html"), fixture("ht_article.html")

        def get(url, *a, **k):
            if url == "https://thehimalayantimes.com/nepal":
                return FakeResponse(listing)
            if url in broken:
                raise RuntimeError("404 for " + url)
            return FakeResponse(page)
        return get

    def test_fetch_skips_a_broken_article(self):
        links = news.article_links(fixture("ht_nepal.html"), "https://thehimalayantimes.com")[:3]
        self.assertEqual(len(links), 3)
        with unittest.mock.patch.object(news, "get", side_effect=self._get(broken={links[0]})):
            arts = news.fetch("ht", max_articles=3)
        self.assertEqual([a["url"] for a in arts], links[1:])

    def test_fetch_raises_when_every_article_fails(self):
        links = news.article_links(fixture("ht_nepal.html"), "https://thehimalayantimes.com")[:2]
        with unittest.mock.patch.object(news, "get", side_effect=self._get(broken=set(links))):
            with self.assertRaises(news.SourceError):
                news.fetch("ht", max_articles=2)

    def test_fetch_raises_when_listing_has_no_article_links(self):
        html = "<html><body><a href='/about'>About</a><a href='/privacy'>Privacy</a></body></html>"
        with unittest.mock.patch.object(news, "get", return_value=FakeResponse(html)):
            with self.assertRaises(news.SourceError):
                news.fetch("ktp")

    def test_quiet_day_with_no_road_stories_is_not_an_error(self):
        html = "<html><body><a href='/national/2026/12/14/budget-session-begins'>Budget</a></body></html>"
        with unittest.mock.patch.object(news, "get", return_value=FakeResponse(html)):
            self.assertEqual(news.fetch("ktp"), [])


class NewsTests(unittest.TestCase):
    def test_ktp_listing_keeps_only_road_topics(self):
        links = news.article_links(fixture("ktp_national.html"), "https://kathmandupost.com")
        self.assertTrue(all(l.startswith("https://kathmandupost.com/national/") for l in links))
        self.assertTrue(all(news.ROAD_TOPIC.search(l) for l in links))
        self.assertEqual(len(links), len(set(links)))

    def test_ht_listing_finds_road_articles(self):
        links = news.article_links(fixture("ht_nepal.html"), "https://thehimalayantimes.com")
        self.assertIn("https://thehimalayantimes.com/nepal/narayanghat-mugling-road-closure-hours-revised-to-ease-travel", links)

    def test_ktp_article_sentences_and_url_date(self):
        url = "https://kathmandupost.com/national/2026/10/31/rain-triggers-landslides-washes-away-roads-and-disrupts-travel-across-nepal"
        art = news.article(fixture("ktp_article.html"), url)
        self.assertEqual(art["published_at"].date().isoformat(), "2026-10-31")
        self.assertTrue(any("Krishnabhir" in s for s in art["sentences"]))
        self.assertFalse(any(s.lower().startswith(("subscribe", "share", "more")) for s in art["sentences"]))
        self.assertTrue(all(len(s) >= 25 for s in art["sentences"]))

    def test_ht_article_uses_published_metadata(self):
        url = "https://thehimalayantimes.com/nepal/narayanghat-mugling-road-closure-hours-revised-to-ease-travel"
        art = news.article(fixture("ht_article.html"), url)
        self.assertEqual(art["published_at"].date().isoformat(), "2026-12-14")
        # 10:44:23 Nepal time (+05:45) is 04:59:23 UTC
        self.assertEqual(art["published_at"].isoformat(), "2026-12-14T04:59:23")
        self.assertTrue(any("Narayanghat-Mugling" in s for s in art["sentences"]))

    def test_zone_less_timestamp_is_nepal_time(self):
        html = '<meta property="article:published_time" content="2026-12-14 10:44:23" /><p>x</p>'
        art = news.article(html, "https://thehimalayantimes.com/nepal/x")
        self.assertEqual(art["published_at"].isoformat(), "2026-12-14T04:59:23")


class WeatherTests(unittest.TestCase):
    def test_parse_hours(self):
        out = weather.parse(json.loads(fixture("openmeteo_lukla.json")))
        self.assertEqual(len(out["hours"]), 48)
        h = out["hours"][0]
        self.assertEqual(set(h), {"time", "cloud_low", "visibility_m", "gust_kmh", "precip_mm"})
        self.assertIsInstance(h["time"], datetime)


if __name__ == "__main__":
    unittest.main()
