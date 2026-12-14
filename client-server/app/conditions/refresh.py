"""Fetch every live source, store what is new, and log each run.

CLI (e.g. a Render cron job):   python -m app.conditions.refresh
In-app: ensure_fresh() starts a background refresh when the data is stale."""

import hashlib
import json
import logging
import os
import threading
from datetime import datetime, timedelta

from ..database import db
from . import corridors, extract, flight
from .models import RoadAlert, SourceRun, WeatherSnapshot
from .sources import bipad, news, weather

log = logging.getLogger(__name__)
SOURCES = ("bipad", "news_ktp", "news_ht", "weather_hubs")
BIPAD_TTL = timedelta(hours=72)
_lock = threading.Lock()


def _snap_highway(lat, lon):
    best, best_d = None, extract.SNAP_KM
    for key in corridors.CORRIDORS:
        d = corridors.distance_to_polyline_km(lat, lon, corridors.polyline(key))
        if d <= best_d:
            best, best_d = key, d
    return best


def _store(rows):
    """Insert alert dicts whose content_hash is new. Returns how many were stored."""
    hashes = {r["content_hash"] for r in rows}
    known = {h for (h,) in db.session.query(RoadAlert.content_hash)
             .filter(RoadAlert.content_hash.in_(hashes)).all()} if hashes else set()
    stored = 0
    for r in rows:
        if r["content_hash"] in known:
            continue
        known.add(r["content_hash"])
        db.session.add(RoadAlert(**dict(r, section=(r.get("section") or "")[:255])))
        stored += 1
    return stored


def _bipad():
    items = bipad.fetch(days=3)
    rows = [{"source": "bipad", "url": i["url"], "published_at": i["published_at"], "status": i["hazard"],
             "highway": _snap_highway(i["lat"], i["lon"]), "section": i.get("title") or "",
             "lat": i["lat"], "lon": i["lon"], "confidence": 1.0, "sentence": i.get("title") or "",
             "content_hash": hashlib.sha1(("bipad:" + i["url"]).encode()).hexdigest(),
             "expires_at": i["published_at"] + BIPAD_TTL} for i in items]
    return len(items), _store(rows)


def _news(site):
    articles = news.fetch(site)
    rows = [a for art in articles for a in extract.alerts_from_article(art)]
    return len(articles), _store(rows)


def weather_points():
    from app.planner.data import HUBS
    pts = {(round(h["lat"], 2), round(h["lon"], 2)) for h in HUBS.values()}
    pts |= {(round(lat, 2), round(lon, 2)) for lat, lon in flight.AIRSTRIPS.values()}
    return sorted(pts)


def _weather_hubs():
    stored = 0
    pts = weather_points()
    for lat, lon in pts:
        raw = weather.fetch(lat, lon, days=7)
        key = f"{lat:.2f},{lon:.2f}"
        snap = WeatherSnapshot.query.filter_by(key=key).first() or WeatherSnapshot(key=key, lat=lat, lon=lon)
        snap.payload = json.dumps(raw)
        snap.fetched_at = datetime.utcnow()
        db.session.add(snap)
        stored += 1
    return len(pts), stored


RUNNERS = {"bipad": _bipad, "news_ktp": lambda: _news("ktp"), "news_ht": lambda: _news("ht"),
           "weather_hubs": _weather_hubs}


def run(sources=SOURCES):
    """Run each source independently; one failing never stops the others."""
    out = []
    for name in sources:
        rec = SourceRun(source=name, started_at=datetime.utcnow())
        db.session.add(rec)
        db.session.commit()
        try:
            rec.fetched, rec.stored = RUNNERS[name]()
            rec.error = None
        except Exception as exc:  # network, parsing or DB errors: log and move on
            db.session.rollback()
            rec = db.session.get(SourceRun, rec.id)
            rec.error = f"{type(exc).__name__}: {exc}"[:2000]
            log.warning("refresh %s failed: %s", name, rec.error)
        rec.finished_at = datetime.utcnow()
        db.session.commit()
        out.append(rec.to_dict())
    if os.getenv("WATCH_EMAILS", "1") != "0":
        try:
            from . import watch
            watch.notify(datetime.utcnow())
        except Exception as exc:  # emails are best-effort; never fail the refresh
            db.session.rollback()
            log.warning("watch notify failed: %s", exc)
    return out


def ensure_fresh(max_age_h=3):
    """Start a background refresh if the newest run is older than max_age_h.

    Returns True when a refresh was started. Disabled with CONDITIONS_AUTO_REFRESH=0."""
    if os.environ.get("CONDITIONS_AUTO_REFRESH", "1") == "0":
        return False
    latest = SourceRun.query.order_by(SourceRun.started_at.desc()).first()
    if latest and datetime.utcnow() - latest.started_at < timedelta(hours=max_age_h):
        return False
    if not _lock.acquire(blocking=False):
        return False
    from flask import current_app
    app = current_app._get_current_object()

    def work():
        try:
            with app.app_context():
                run()
        except Exception:  # never let a background thread crash the worker
            log.exception("background refresh failed")
        finally:
            _lock.release()

    threading.Thread(target=work, name="conditions-refresh", daemon=True).start()
    return True


if __name__ == "__main__":
    from app.app import create_app
    with create_app().app_context():
        for r in run():
            print(r)
