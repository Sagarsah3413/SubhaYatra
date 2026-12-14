"""Match live alerts and forecasts to the legs of a plan, and decide verdicts.

Verdict policy (docs/superpowers/specs/2026-12-14-trip-companion-design.md):
- blocked: a news `blocked` alert with confidence >= 0.6, at most 48 h old, on the
  leg, not cleared by a later `resumed` within 5 km (a same-time report from another
  article makes it `caution`: the order is unknown).
- caution: `one_way`; `timed_closure` (a daily closure window); `blocked` below 0.6 ("unconfirmed") or older than 48 h; a BIPAD
  landslide/flood within 5 km in the last 72 h; > 20 mm rain on the travel day;
  high mountain-flight risk.
- Legs more than 7 days away: road problems are at most `caution`, because they
  describe today, not the travel date."""

import json
from datetime import timedelta

from app.planner import routing

from . import corridors, flight

BUFFER_KM = 5
CONFIRMED = 0.6
NEWS_MAX_AGE = timedelta(hours=48)
BIPAD_MAX_AGE = timedelta(hours=72)
RAIN_MM_DAY = 20
FORECAST_DAYS = 7          # today .. today + 6
WEATHER_RADIUS_KM = 60
ROAD_STATUSES = {"blocked", "one_way", "timed_closure"}
HAZARDS = {"landslide", "flood"}
RANK = {"clear": 0, "unknown": 1, "caution": 2, "blocked": 3}
# Road data older than this (or never fetched) cannot vouch for a clear road: the leg is "unknown".
STALE_AFTER = timedelta(hours=12)
ROAD_SOURCES = ("bipad", "news_ktp", "news_ht", "news")  # "news": runs logged before the split
_UNSET = object()


def _worst(*verdicts):
    return max(verdicts, key=RANK.get, default="clear")


def _on_leg(a, poly, highways):
    if a.get("lat") is not None and a.get("lon") is not None:
        return corridors.distance_to_polyline_km(a["lat"], a["lon"], poly) <= BUFFER_KM
    return bool(a.get("highway")) and a["highway"] in highways


def _same_spot(resumed, a):
    if None not in (resumed.get("lat"), resumed.get("lon"), a.get("lat"), a.get("lon")):
        return corridors.haversine_km(resumed["lat"], resumed["lon"], a["lat"], a["lon"]) <= BUFFER_KM
    return bool(resumed.get("highway")) and resumed["highway"] == a.get("highway")  # highway-level reopening


def _clears(resumed, a):
    """How a `resumed` report bears on a problem at the same spot: "clear", "conflict" or None.

    A strictly later report clears it. Sentences of one article share its publish time, so
    within one article the later sentence (higher id, stored in reading order) wins. Two
    articles with the same time (URL-only dates) cannot be ordered: that is a conflict."""
    if not _same_spot(resumed, a):
        return None
    if resumed["published_at"] > a["published_at"]:
        return "clear"
    if resumed["published_at"] < a["published_at"]:
        return None
    if resumed.get("url") == a.get("url"):
        return "clear" if (resumed.get("id") or 0) > (a.get("id") or 0) else None
    return "conflict"


def _public(a, effect, **extra):
    out = {k: a.get(k) for k in ("id", "source", "url", "status", "highway", "section", "lat", "lon",
                                 "confidence", "sentence")}
    out["published_at"] = a["published_at"].isoformat()
    out["effect"] = effect
    out.update(extra)
    return out


def leg_verdict(leg_poly, alerts, now, highways=()):
    live = [a for a in alerts if a["expires_at"] > now and _on_leg(a, leg_poly, highways)]
    resumed = [a for a in live if a["status"] == "resumed"]
    verdict, shown = "clear", []
    for a in live:
        age = now - a["published_at"]
        if a["status"] in ROAD_STATUSES:
            outcomes = {_clears(r, a) for r in resumed}
            if "clear" in outcomes:
                continue
            conflict = "conflict" in outcomes
            if a["status"] in ("one_way", "timed_closure"):
                effect = "caution"
                note = "one-way traffic" if a["status"] == "one_way" else "timed closure: plan around the hours"
                shown.append(_public(a, effect, unconfirmed=False, note=note))
            else:
                unconfirmed = a["confidence"] < CONFIRMED
                old = age > NEWS_MAX_AGE
                effect = "caution" if unconfirmed or old or conflict else "blocked"
                note = ("unconfirmed report" if unconfirmed else "report older than 48 h" if old
                        else "conflicting reports: blocked and reopened" if conflict else "road blocked")
                shown.append(_public(a, effect, unconfirmed=unconfirmed, note=note))
        elif a["status"] in HAZARDS and a["source"] == "bipad":
            if age > BIPAD_MAX_AGE:
                continue
            effect = "caution"
            shown.append(_public(a, effect, unconfirmed=False, note=f"{a['status']} reported nearby"))
        else:
            continue
        verdict = _worst(verdict, effect)
    shown.sort(key=lambda x: (-RANK[x["effect"]], x["published_at"]), reverse=False)
    return {"verdict": verdict, "alerts": shown}


def _nearest_snapshot(lat, lon, snapshots, radius_km=WEATHER_RADIUS_KM):
    best, best_d = None, radius_km
    for s in snapshots:
        d = corridors.haversine_km(lat, lon, s["lat"], s["lon"])
        if d <= best_d:
            best, best_d = s, d
    return best


def _day_hours(snapshot, day):
    return [h for h in snapshot["hours"] if h["time"].date() == day] if snapshot else []


def _legs(plan):
    """(day, transfer, from_point, to_point) for each travel day."""
    prev = plan.get("start") or {}
    for d in plan.get("dailyPlan") or []:
        place = d.get("place") or {}
        t = d.get("transfer")
        if isinstance(t, dict):
            yield d.get("day"), t, prev, place
        if place.get("lat") is not None:
            prev = place


def _has_coords(p):
    return isinstance(p.get("lat"), (int, float)) and isinstance(p.get("lon"), (int, float))


def _suggest(day, t, leg):
    route = f"{t.get('from')}–{t.get('to')}"
    out = []
    problems = [a for a in leg["alerts"] if a["effect"] == leg["verdict"]]
    where = next((a["section"] for a in problems if a.get("section")), None)
    where = f" at {where}" if where else ""
    if leg["verdict"] == "blocked":
        alt = (t.get("alt_mode") or "")
        if "flight" in alt.lower():
            hrs = f", about {t['alt_hours']} h" if t.get("alt_hours") else ""
            out.append(f"Day {day}: the {route} road is blocked{where}. Fly instead ({alt}{hrs}).")
        else:
            out.append(f"Day {day}: the {route} road is blocked{where}. "
                       "Add a spare day before this leg, or reorder your stops.")
    elif any(a["effect"] == "caution" for a in leg["alerts"]):
        out.append(f"Day {day}: road problems reported on {route}{where}. Allow extra time.")
    if leg["weather"] and leg["weather"]["precip_mm"] > RAIN_MM_DAY:
        out.append(f"Day {day}: heavy rain forecast ({leg['weather']['precip_mm']:.0f} mm). "
                   "Start early and allow extra time.")
    if leg["flight"] and leg["flight"]["level"] == "high":
        out.append(f"Day {day}: mountain-flight risk is high ({'; '.join(leg['flight']['reasons'][:2])}). "
                   "Keep a spare day after this flight.")
    return out


def check_plan(plan, start_date, now, alerts=None, snapshots=None, last_run=_UNSET):
    """`last_run` is the last successful road-source run (None: never). Omitted args load from the DB."""
    if alerts is None or snapshots is None or last_run is _UNSET:
        db_alerts, db_snaps, db_last = load_state(now)
        alerts = db_alerts if alerts is None else alerts
        snapshots = db_snaps if snapshots is None else snapshots
        last_run = db_last if last_run is _UNSET else last_run
    stale = last_run is None or now - last_run > STALE_AFTER
    today = now.date()
    horizon = today + timedelta(days=FORECAST_DAYS - 1)
    legs, suggestions, beyond, within = [], [], [], False
    for day, t, a, b in _legs(plan):
        if not (_has_coords(a) and _has_coords(b)):
            continue
        when = start_date + timedelta(days=(day or 1) - 1) if start_date else None
        mode = (t.get("mode") or "").lower()
        has_flight = "flight" in mode
        parts = [x for x in (t.get("legs") or []) if isinstance(x, dict)]
        road_parts = [x for x in parts if "flight" not in (x.get("mode") or "").lower()]
        is_flight = has_flight and not road_parts
        leg = {"day": day, "date": when.isoformat() if when else None, "from": t.get("from"),
               "to": t.get("to"), "mode": t.get("mode"), "verdict": "clear", "alerts": [],
               "weather": None, "flight": None}
        if not is_flight:
            ha = {"key": routing.nearest_hub(a), "lat": a["lat"], "lon": a["lon"]}
            hb = {"key": routing.nearest_hub(b), "lat": b["lat"], "lon": b["lon"]}
            names = corridors.corridor_names_for_leg(ha, hb) if ha["key"] != hb["key"] else []
            poly = [(a["lat"], a["lon"])] + corridors.corridor_for_leg(ha, hb) + [(b["lat"], b["lon"])] \
                if names else [(a["lat"], a["lon"]), (b["lat"], b["lon"])]
            road = leg_verdict(poly, alerts, now, highways=names)
            leg["alerts"] = road["alerts"]
            leg["verdict"] = road["verdict"]
            if stale and leg["verdict"] == "clear":
                leg["verdict"] = "unknown"
            if when and when > today + timedelta(days=7) and leg["verdict"] == "blocked":
                leg["verdict"] = "caution"
                for x in leg["alerts"]:
                    if x["effect"] == "blocked":
                        x["effect"] = "caution"
                        x["note"] = "blocked today; may reopen before your travel date"
        if when and today <= when <= horizon:
            within = True
            snap = _nearest_snapshot(b["lat"], b["lon"], snapshots)
            hours = _day_hours(snap, when)
            if hours:
                rain = sum(h.get("precip_mm") or 0 for h in hours)
                leg["weather"] = {"precip_mm": round(rain, 1),
                                  "max_gust_kmh": max((h.get("gust_kmh") or 0) for h in hours)}
                if rain > RAIN_MM_DAY:
                    leg["verdict"] = _worst(leg["verdict"], "caution")
            where = " ".join([mode, str(t.get("to") or ""), str(t.get("from") or "")])
            strip = flight.airstrip_in(where) if has_flight else None
            if strip:
                fsnap = _nearest_snapshot(*strip[1], snapshots, radius_km=30)
                fhours = _day_hours(fsnap, when)
                if fhours:
                    leg["flight"] = dict(flight.risk(fhours), airstrip=strip[0].title())
                    if leg["flight"]["level"] == "high":
                        leg["verdict"] = _worst(leg["verdict"], "caution")
        elif when and when > horizon:
            beyond.append(when)
        suggestions += _suggest(day, t, leg)
        legs.append(leg)
    return {
        "verdict": _worst(*(l["verdict"] for l in legs)),
        "legs": legs,
        "suggestions": suggestions,
        "data_age_minutes": int((now - last_run).total_seconds() // 60) if last_run else None,
        "data_stale": stale,
        "forecast_from": (min(beyond) - timedelta(days=FORECAST_DAYS - 1)) if beyond else None,
        "forecast_partial": bool(beyond) and within,
    }


def load_state(now):
    """Active alerts, parsed weather snapshots and the last successful run, from the DB."""
    from .models import RoadAlert, SourceRun, WeatherSnapshot
    from .sources import weather
    alerts = [{"id": a.id, "source": a.source, "url": a.url, "published_at": a.published_at,
               "status": a.status, "highway": a.highway, "section": a.section, "lat": a.lat, "lon": a.lon,
               "confidence": a.confidence, "sentence": a.sentence, "expires_at": a.expires_at}
              for a in RoadAlert.query.filter(RoadAlert.expires_at > now).all()]
    snaps = []
    for s in WeatherSnapshot.query.all():
        try:
            snaps.append({"lat": s.lat, "lon": s.lon, "hours": weather.parse(json.loads(s.payload))["hours"]})
        except (ValueError, TypeError, KeyError):
            continue
    last = SourceRun.query.filter(SourceRun.source.in_(ROAD_SOURCES), SourceRun.error.is_(None),
                                  SourceRun.finished_at.isnot(None)) \
        .order_by(SourceRun.finished_at.desc()).first()
    return alerts, snaps, last.finished_at if last else None
