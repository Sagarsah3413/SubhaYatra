"""Live-conditions verdicts, flight risk, refresh orchestration and the check endpoint."""

import json
import os
import sys
import unittest
from datetime import date, datetime, timedelta
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from app.conditions import flight, match  # noqa: E402

NOW = datetime(2026, 12, 14, 6, 0)
KTM = {"name": "Kathmandu", "lat": 27.7172, "lon": 85.3240}
PHEWA = {"name": "Phewa Lake", "lat": 28.2153, "lon": 83.9456}


def plan(mode="tourist bus", alt_mode="flight", alt_hours=0.5):
    return {"start": KTM, "dailyPlan": [
        {"day": 1, "place": PHEWA, "transfer": {"from": "Kathmandu", "to": "Phewa Lake", "mode": mode,
                                                 "hours": 7, "alt_mode": alt_mode, "alt_hours": alt_hours}},
        {"day": 2, "place": PHEWA, "transfer": None},
    ]}


def alert(status="blocked", conf=0.9, lat=27.8100, lon=84.8050, highway="prithvi", age_h=2,
          source="news", section="Krishnabhir", expires_in_h=70, aid=1):
    pub = NOW - timedelta(hours=age_h)
    return {"id": aid, "source": source, "url": "https://example.test/%d" % aid, "published_at": pub,
            "status": status, "highway": highway, "section": section, "lat": lat, "lon": lon,
            "confidence": conf, "sentence": "s", "expires_at": NOW + timedelta(hours=expires_in_h)}


def check(alerts, start=None, snapshots=(), p=None):
    return match.check_plan(p or plan(), start, NOW, alerts=alerts, snapshots=list(snapshots),
                            last_run=NOW - timedelta(minutes=30))


class VerdictTests(unittest.TestCase):
    def test_blocked_news_alert_blocks_matching_leg(self):
        r = check([alert()])
        self.assertEqual(r["verdict"], "blocked")
        self.assertEqual(r["legs"][0]["verdict"], "blocked")
        self.assertEqual(r["legs"][0]["alerts"][0]["url"], "https://example.test/1")
        self.assertEqual(r["data_age_minutes"], 30)

    def test_highway_only_alert_matches_by_name(self):
        r = check([alert(lat=None, lon=None)])
        self.assertEqual(r["legs"][0]["verdict"], "blocked")

    def test_low_confidence_is_caution_unconfirmed(self):
        r = check([alert(conf=0.45)])
        self.assertEqual(r["legs"][0]["verdict"], "caution")
        self.assertTrue(r["legs"][0]["alerts"][0]["unconfirmed"])

    def test_old_blocked_report_is_caution(self):
        r = check([alert(age_h=60)])
        self.assertEqual(r["legs"][0]["verdict"], "caution")

    def test_one_way_is_caution(self):
        self.assertEqual(check([alert(status="one_way")])["legs"][0]["verdict"], "caution")

    def test_timed_closure_is_caution(self):
        r = check([alert(status="timed_closure")])
        self.assertEqual(r["legs"][0]["verdict"], "caution")
        self.assertIn("timed", r["legs"][0]["alerts"][0]["note"])

    def test_resumed_clears_blocked(self):
        r = check([alert(age_h=10, aid=1), alert(status="resumed", age_h=1, aid=2)])
        self.assertEqual(r["legs"][0]["verdict"], "clear")

    def test_older_resumed_does_not_clear_newer_blocked(self):
        r = check([alert(age_h=1, aid=1), alert(status="resumed", age_h=10, aid=2)])
        self.assertEqual(r["legs"][0]["verdict"], "blocked")

    def test_resumed_later_in_same_article_clears_blocked(self):
        b = alert(age_h=3, aid=1)
        r = dict(alert(status="resumed", age_h=3, aid=2), url=b["url"])
        self.assertEqual(check([b, r])["legs"][0]["verdict"], "clear")

    def test_blocked_later_in_same_article_stays_blocked(self):
        r = alert(status="resumed", age_h=3, aid=1)
        b = dict(alert(age_h=3, aid=2), url=r["url"])
        self.assertEqual(check([r, b])["legs"][0]["verdict"], "blocked")

    def test_same_time_reports_from_different_articles_are_caution(self):
        res = check([alert(age_h=3, aid=1), alert(status="resumed", age_h=3, aid=2)])
        self.assertEqual(res["legs"][0]["verdict"], "caution")
        self.assertIn("conflicting", res["legs"][0]["alerts"][0]["note"])

    def test_resumed_without_highway_clears_by_distance(self):
        r = check([alert(age_h=5, aid=1), alert(status="resumed", age_h=1, aid=2, highway=None)])
        self.assertEqual(r["legs"][0]["verdict"], "clear")

    def test_no_road_data_yet_is_unknown_not_clear(self):
        r = match.check_plan(plan(), None, NOW, alerts=[], snapshots=[], last_run=None)
        self.assertEqual(r["verdict"], "unknown")
        self.assertEqual(r["legs"][0]["verdict"], "unknown")
        self.assertIsNone(r["data_age_minutes"])

    def test_stale_road_data_is_unknown_not_clear(self):
        r = match.check_plan(plan(), None, NOW, alerts=[], snapshots=[], last_run=NOW - timedelta(hours=13))
        self.assertEqual(r["verdict"], "unknown")
        self.assertTrue(r["data_stale"])

    def test_stale_data_still_reports_a_known_block(self):
        r = match.check_plan(plan(), None, NOW, alerts=[alert()], snapshots=[], last_run=NOW - timedelta(hours=13))
        self.assertEqual(r["verdict"], "blocked")

    def test_fresh_road_data_with_nothing_reported_is_clear(self):
        r = check([])
        self.assertEqual(r["verdict"], "clear")
        self.assertFalse(r["data_stale"])

    def test_resumed_elsewhere_on_highway_does_not_clear(self):
        far = alert(status="resumed", age_h=1, aid=2, lat=28.0, lon=84.27, section="Damauli")
        self.assertEqual(check([alert(age_h=5), far])["legs"][0]["verdict"], "blocked")

    def test_bipad_landslide_within_5km_is_caution(self):
        a = alert(source="bipad", status="landslide", lat=27.83, lon=84.80, highway=None, age_h=20)
        self.assertEqual(check([a])["legs"][0]["verdict"], "caution")

    def test_old_bipad_ignored(self):
        a = alert(source="bipad", status="landslide", lat=27.83, lon=84.80, highway=None, age_h=80)
        self.assertEqual(check([a])["legs"][0]["verdict"], "clear")

    def test_far_alert_ignored(self):
        a = alert(lat=26.45, lon=87.27, highway="mahendra", section="Itahari")
        self.assertEqual(check([a])["verdict"], "clear")

    def test_expired_alert_ignored(self):
        self.assertEqual(check([alert(expires_in_h=-1)])["verdict"], "clear")

    def test_blocked_road_suggests_flight_when_available(self):
        r = check([alert()])
        self.assertTrue(any("flight" in s.lower() for s in r["suggestions"]), r["suggestions"])

    def test_blocked_road_without_flight_suggests_buffer(self):
        r = check([alert()], p=plan(alt_mode=None, alt_hours=None))
        self.assertTrue(any("buffer" in s.lower() or "spare day" in s.lower() for s in r["suggestions"]))

    def test_flight_leg_ignores_road_alerts(self):
        r = check([alert()], p=plan(mode="flight", alt_mode="tourist bus", alt_hours=7))
        self.assertEqual(r["legs"][0]["verdict"], "clear")

    def test_far_future_trip_downgrades_road_block_to_caution(self):
        r = check([alert()], start=date(2027, 2, 1))
        self.assertEqual(r["legs"][0]["verdict"], "caution")


def _hours(day, **over):
    base = {"cloud_low": 10, "visibility_m": 20000, "gust_kmh": 10, "precip_mm": 0}
    base.update(over)
    return [dict(base, time=datetime(day.year, day.month, day.day, h)) for h in range(24)]


class FlightAndWeatherTests(unittest.TestCase):
    def test_flight_risk_high_on_low_cloud(self):
        r = flight.risk(_hours(date(2026, 12, 15), cloud_low=80))
        self.assertEqual(r["level"], "high")
        self.assertTrue(any("cloud" in x for x in r["reasons"]))

    def test_flight_risk_medium_and_low(self):
        self.assertEqual(flight.risk(_hours(date(2026, 12, 15), gust_kmh=30))["level"], "medium")
        self.assertEqual(flight.risk(_hours(date(2026, 12, 15)))["level"], "low")

    def test_flight_risk_only_counts_morning_hours(self):
        hrs = _hours(date(2026, 12, 15))
        for h in hrs:
            if h["time"].hour >= 14:
                h["cloud_low"] = 100
        self.assertEqual(flight.risk(hrs)["level"], "low")

    def test_heavy_rain_on_travel_day_is_caution(self):
        day = date(2026, 12, 15)
        snap = {"lat": 28.21, "lon": 83.99, "hours": _hours(day, precip_mm=1.5)}  # 36 mm/day
        r = check([], start=day, snapshots=[snap])
        self.assertEqual(r["legs"][0]["verdict"], "caution")
        self.assertGreater(r["legs"][0]["weather"]["precip_mm"], 20)

    def test_mountain_flight_high_risk_is_caution(self):
        day = date(2026, 12, 15)
        lukla = {"lat": 27.69, "lon": 86.73, "hours": _hours(day, cloud_low=90)}
        p = {"start": KTM, "dailyPlan": [{"day": 1, "place": {"name": "Everest", "lat": 27.9881, "lon": 86.925},
                                           "transfer": {"from": "Kathmandu", "to": "Everest",
                                                        "mode": "flight to Lukla", "hours": 3}}]}
        r = check([], start=day, snapshots=[lukla], p=p)
        self.assertEqual(r["legs"][0]["flight"]["level"], "high")
        self.assertEqual(r["legs"][0]["verdict"], "caution")

    def test_trek_flight_via_manthali_checks_lukla_and_road(self):
        from app.planner import engine
        day = date(2026, 12, 15)
        ebc = engine.build_plan({"place_ids": [1], "days": 14, "month": 10})
        lukla = {"lat": 27.69, "lon": 86.73, "hours": _hours(day, cloud_low=90)}
        r = check([], start=day, snapshots=[lukla], p=ebc)
        first = r["legs"][0]
        self.assertIn("Manthali", first["mode"])
        self.assertEqual(first["flight"]["level"], "high")
        self.assertEqual(first["flight"]["airstrip"], "Lukla")
        self.assertNotEqual(first["verdict"], "clear")  # road part checked (fresh data, no alerts -> clear) + flight high
        exit_leg = next(l for l in r["legs"] if l["to"] == "Kathmandu")
        self.assertIsNotNone(exit_leg)

    def test_check_without_forecast_window_reports_forecast_from(self):
        r = check([], start=date(2027, 1, 20))
        self.assertEqual(r["forecast_from"], date(2027, 1, 14))
        self.assertIsNone(r["legs"][0]["weather"])

    def test_trip_partly_inside_forecast_window_is_partial(self):
        p = {"start": KTM, "dailyPlan": [
            {"day": 1, "place": PHEWA, "transfer": {"from": "Kathmandu", "to": "Phewa Lake", "mode": "tourist bus", "hours": 7}},
            {"day": 9, "place": KTM, "transfer": {"from": "Phewa Lake", "to": "Kathmandu", "mode": "tourist bus", "hours": 7}},
        ]}
        r = check([], start=date(2026, 12, 15), p=p)
        self.assertTrue(r["forecast_partial"])
        self.assertEqual(r["forecast_from"], date(2026, 12, 17))
        self.assertFalse(check([], start=date(2027, 1, 20))["forecast_partial"])

    def test_no_start_date_no_forecast(self):
        r = check([])
        self.assertIsNone(r["forecast_from"])
        self.assertEqual(r["verdict"], "clear")


class RefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.app import create_app
        cls.app = create_app()

    def test_refresh_survives_one_source_failing(self):
        from app.conditions import refresh
        with self.app.app_context(), \
                mock.patch.object(refresh.bipad, "fetch", side_effect=RuntimeError("boom")), \
                mock.patch.object(refresh.news, "fetch", return_value=[]), \
                mock.patch.object(refresh.weather, "fetch", return_value={"hourly": {"time": []}}):
            runs = refresh.run()
            by = {r["source"]: r for r in runs}
            self.assertIn("boom", by["bipad"]["error"])
            self.assertIsNone(by["news_ktp"]["error"])
            self.assertIsNone(by["news_ht"]["error"])
            self.assertIsNone(by["weather_hubs"]["error"])

    def test_data_age_counts_road_sources_only(self):
        from app.conditions import match as m
        from app.conditions.models import SourceRun
        from app.database import db
        future = datetime.utcnow() + timedelta(days=365)
        with self.app.app_context():
            run = SourceRun(source="weather_hubs", started_at=future, finished_at=future)
            db.session.add(run)
            db.session.commit()
            try:
                _, _, last = m.load_state(datetime.utcnow())
                self.assertNotEqual(last, future)
            finally:
                db.session.delete(run)
                db.session.commit()

    def test_one_news_site_down_does_not_stop_the_other(self):
        from app.conditions import refresh

        def fetch(site, **k):
            if site == "ktp":
                raise refresh.news.SourceError("listing down")
            return []
        with self.app.app_context(), mock.patch.object(refresh.news, "fetch", side_effect=fetch):
            by = {r["source"]: r for r in refresh.run(sources=("news_ktp", "news_ht"))}
        self.assertIn("listing down", by["news_ktp"]["error"])
        self.assertIsNone(by["news_ht"]["error"])

    def test_refresh_stores_bipad_alert_once(self):
        from app.conditions import refresh
        from app.conditions.models import RoadAlert
        from app.database import db
        item = {"source": "bipad", "url": "https://bipadportal.gov.np/incidents/?id=test-999",
                "published_at": datetime.utcnow(), "hazard": "landslide", "lat": 27.81, "lon": 84.80,
                "title": "Landslide at test"}
        with self.app.app_context():
            try:
                with mock.patch.object(refresh.bipad, "fetch", return_value=[item]):
                    first = refresh.run(sources=("bipad",))[0]
                    second = refresh.run(sources=("bipad",))[0]
                self.assertEqual(first["stored"], 1)
                self.assertEqual(second["stored"], 0)
                a = RoadAlert.query.filter_by(url=item["url"]).one()
                self.assertEqual(a.highway, "prithvi")
            finally:
                RoadAlert.query.filter_by(url=item["url"]).delete()
                db.session.commit()


class EndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.app import create_app
        cls.client = create_app().test_client()

    def test_check_endpoint_400_on_bad_body(self):
        for body in ("not json", json.dumps([1]), json.dumps({}), json.dumps({"plan": {"dailyPlan": "x"}}),
                     json.dumps({"plan": plan(), "start_date": "2026-13-45"})):
            r = self.client.post("/api/conditions/check", data=body, content_type="application/json")
            self.assertEqual(r.status_code, 400, body)
            self.assertIn("error", r.get_json())

    def test_check_endpoint_ok(self):
        r = self.client.post("/api/conditions/check", json={"plan": plan(), "start_date": "2026-12-20"})
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertIn(body["verdict"], {"clear", "caution", "blocked"})
        self.assertEqual(len(body["legs"]), 1)

    def test_alerts_and_status_endpoints(self):
        r = self.client.get("/api/conditions/alerts?hours=48")
        self.assertEqual(r.status_code, 200)
        self.assertIn("alerts", r.get_json())
        self.assertEqual(self.client.get("/api/conditions/alerts?hours=abc").status_code, 400)
        r = self.client.get("/api/conditions/status")
        self.assertEqual(r.status_code, 200)
        self.assertIn("sources", r.get_json())
