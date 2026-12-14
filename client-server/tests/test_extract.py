import os
import unittest

from app.conditions import corridors, extract
from app.conditions.corridors import haversine_km

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def _read(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return f.read()


class CorridorTests(unittest.TestCase):
    def test_all_corridors_defined(self):
        self.assertEqual(set(corridors.CORRIDORS), {
            "prithvi", "mugling_narayangadh", "mahendra", "siddhartha", "araniko",
            "pasang_lhamu", "bp", "beni_jomsom", "karnali"})
        for c in corridors.CORRIDORS.values():
            self.assertGreaterEqual(len(c["points"]), 2)
            self.assertTrue(c["aliases"])

    def test_distance_zero_on_vertex_and_far_for_biratnagar(self):
        poly = corridors.polyline("prithvi")
        lat, lon = poly[3]
        self.assertAlmostEqual(corridors.distance_to_polyline_km(lat, lon, poly), 0.0, places=3)
        self.assertGreater(corridors.distance_to_polyline_km(26.4525, 87.2718, poly), 50)

    def test_distance_midpoint_of_segment_is_small(self):
        poly = [(27.0, 85.0), (27.0, 86.0)]
        self.assertLess(corridors.distance_to_polyline_km(27.0, 85.5, poly), 0.5)
        self.assertAlmostEqual(corridors.distance_to_polyline_km(27.1, 85.5, poly), 11.1, delta=0.3)

    def test_corridor_for_leg_uses_hub_table(self):
        ktm = {"key": "kathmandu", "lat": 27.7172, "lon": 85.3240}
        pkr = {"key": "pokhara", "lat": 28.2096, "lon": 83.9856}
        chitwan = {"key": "chitwan", "lat": 27.5291, "lon": 84.3542}
        self.assertEqual(corridors.corridor_names_for_leg(ktm, pkr), ["prithvi"])
        self.assertEqual(corridors.corridor_names_for_leg(ktm, chitwan), ["prithvi", "mugling_narayangadh"])
        poly = corridors.corridor_for_leg(ktm, chitwan)
        self.assertGreater(len(poly), 4)

    def test_corridor_for_unknown_leg_is_straight_line(self):
        a = {"lat": 27.0, "lon": 85.0}
        b = {"lat": 28.0, "lon": 86.0}
        self.assertEqual(corridors.corridor_for_leg(a, b), [(27.0, 85.0), (28.0, 86.0)])

    def test_gazetteer_includes_towns_and_dataset_places(self):
        g = corridors.gazetteer()
        self.assertIn("krishnabhir", g)
        self.assertIn("mugling", g)
        self.assertGreater(len(g), 1000)


class LinkTests(unittest.TestCase):
    def test_link_krishnabhir_prithvi(self):
        r = extract.link("The road is blocked at Krishnabhir on the Prithvi Highway")
        self.assertEqual(r["highway"], "prithvi")
        self.assertTrue(r["places"])
        name, lat, lon = r["places"][0]
        self.assertLess(haversine_km(lat, lon, 27.80, 84.83), 10)

    def test_link_spelling_variants(self):
        self.assertEqual(extract.link("Traffic on the Narayanghat–Muglin road is one-way")["highway"],
                         "mugling_narayangadh")
        self.assertEqual(extract.link("The Arniko Highway at Kodari is blocked")["highway"], "araniko")
        self.assertEqual(extract.link("The East-West Highway near Daunne caved in")["highway"], "mahendra")

    def test_link_first_mentioned_highway_wins(self):
        r = extract.link("The Narayangadh-Muglin road and the Prithvi Highway are blocked")
        self.assertEqual(r["highway"], "mugling_narayangadh")

    def test_link_ignores_short_name_inside_word(self):
        r = extract.link("Officials met to discuss the budget for the numbered roads")
        self.assertIsNone(r["highway"])
        self.assertEqual(r["places"], [])


class ContextTests(unittest.TestCase):
    def test_place_snaps_to_its_corridor(self):
        r = extract.link("Mud and small landslides have blocked parts of the highway at Krishnabhir")
        self.assertEqual(r["highway"], "prithvi")

    def test_title_highway_carries_to_unnamed_sentences(self):
        from app.conditions.sources import news
        art = news.article(_read("ht_article.html"),
                           "https://thehimalayantimes.com/nepal/narayanghat-mugling-road-closure-hours-revised-to-ease-travel")
        alerts = extract.alerts_from_article(art)
        carried = [a for a in alerts if a["highway"] == "mugling_narayangadh"]
        self.assertTrue(carried, alerts)
        self.assertTrue(all(a["confidence"] <= 0.8 for a in carried if "mugling" not in a["sentence"].lower()))

    def test_no_title_highway_no_carry(self):
        art = {"url": "u", "title": "Rain disrupts life", "published_at": None,
               "sentences": ["Traffic has been halted for the second day."]}
        self.assertEqual(extract.alerts_from_article(art), [])


class TimedClosureTests(unittest.TestCase):
    def test_time_window_closure_is_timed(self):
        art = {"url": "u", "title": "", "published_at": None, "sentences": [
            "On the Prithvi Highway traffic will be halted from 11am to 1pm for construction work."]}
        alerts = extract.alerts_from_article(art)
        self.assertEqual([a["status"] for a in alerts], ["timed_closure"])

    def test_time_words_without_window_stay_blocked(self):
        art = {"url": "u", "title": "", "published_at": None, "sentences": [
            "The Prithvi Highway has been completely blocked at Krishnabhir since 11pm on Monday."]}
        self.assertEqual([a["status"] for a in extract.alerts_from_article(art)], ["blocked"])


class ClassifyTests(unittest.TestCase):
    def test_classify_returns_label_and_confidence(self):
        label, conf = extract.classify("The Araniko Highway has been completely blocked by a landslide.")
        self.assertEqual(label, "blocked")
        self.assertTrue(0.25 <= conf <= 1.0)


class ArticleTests(unittest.TestCase):
    def test_fixture_article_yields_blocked_alert_with_coordinates(self):
        from app.conditions.sources import news
        url = "https://kathmandupost.com/national/2026/10/31/x"
        art = news.article(_read("ktp_article.html"), url)
        alerts = extract.alerts_from_article(art)
        self.assertTrue(alerts)
        blocked = [a for a in alerts if a["status"] == "blocked" and a["lat"] is not None]
        self.assertTrue(blocked, alerts)
        a = blocked[0]
        for key in ("source", "url", "published_at", "status", "highway", "section", "lat", "lon",
                    "confidence", "sentence", "content_hash", "expires_at"):
            self.assertIn(key, a)
        self.assertEqual(len(a["content_hash"]), 40)
        self.assertGreater(a["expires_at"], a["published_at"])

    def test_irrelevant_sentences_produce_no_alerts(self):
        art = {"url": "u", "title": "", "published_at": None,
               "sentences": ["The prime minister met the visiting delegation on Monday."]}
        self.assertEqual(extract.alerts_from_article(art), [])
