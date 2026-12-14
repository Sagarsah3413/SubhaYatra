"""Saved-trip watch: email a trip's owner when a confirmed road block lands on their route.

Runs after each conditions refresh. Only trips starting within the next WINDOW_DAYS (or already
under way) are checked, only legs whose verdict is "blocked" count, and each (trip, alert) pair
is emailed at most once, recorded in AlertNotice. A failed send records nothing, so the next
refresh retries it.
"""

import logging
import os
from datetime import timedelta

from ..database import db
from ..models import Itinerary, User
from . import match
from .models import AlertNotice

log = logging.getLogger(__name__)
WINDOW_DAYS = 7


def _app_url():
    return os.getenv("APP_URL", "http://localhost:5173").rstrip("/")


def _message(itin, plan, hits):
    lines = [f"Hi{' ' + itin.user_name if itin.user_name else ''},", "",
             f"A road on your trip \"{plan.get('title') or itin.title}\" is reported blocked:", ""]
    for leg, a in hits:
        place = a.get("section") or a.get("highway") or "the route"
        lines.append(f"- Day {leg['day']} ({(leg['date'] or '')[:10]}), {leg['from']} to {leg['to']}: blocked at {place}.")
        if a.get("sentence"):
            lines.append(f"  Report: \"{a['sentence']}\"")
        lines.append(f"  Source: {a.get('url')}")
    lines += ["", "Check the latest conditions and alternatives in your trip pack:",
              f"{_app_url()}/trip/{itin.share_token}", "",
              "Reports come from Nepali news and the BIPAD disaster portal; confirm locally before you travel.",
              "", "SubhaYatra"]
    return "\n".join(lines)


def notify(now, send=None):
    """Email owners of soon-starting saved trips about new blocking alerts. Returns emails sent."""
    if send is None:
        from ..email_service import send_email as send
    alerts, snaps, last = match.load_state(now)
    if not alerts:
        return 0
    trips = Itinerary.query.filter(Itinerary.plan_json.isnot(None), Itinerary.start_date.isnot(None),
                                   Itinerary.start_date <= now + timedelta(days=WINDOW_DAYS)).all()
    sent = 0
    for itin in trips:
        plan = itin.plan()
        if not plan or not itin.share_token:
            continue
        days = len(plan.get("dailyPlan") or [])
        if itin.start_date + timedelta(days=max(days, 1)) < now:
            continue  # trip already over
        user = User.query.filter_by(clerk_id=itin.clerk_id).first()
        if not user or not user.email:
            continue
        try:
            result = match.check_plan(plan, itin.start_date.date(), now, alerts=alerts, snapshots=snaps, last_run=last)
        except Exception as exc:  # one malformed plan must not stop the others
            log.warning("watch: check failed for itinerary %s: %s", itin.id, exc)
            continue
        done = {n.alert_id for n in AlertNotice.query.filter_by(itinerary_id=itin.id).all()}
        hits, seen = [], set()
        for leg in result["legs"]:
            if leg["verdict"] != "blocked":
                continue
            for a in leg["alerts"]:
                if a.get("effect") == "blocked" and a.get("id") and a["id"] not in done and a["id"] not in seen:
                    seen.add(a["id"])
                    hits.append((leg, a))
        if not hits:
            continue
        subject = f"Road blocked on your {plan.get('title') or itin.title} trip"
        if not send(user.email, subject, _message(itin, plan, hits)):
            continue
        for aid in seen:
            db.session.add(AlertNotice(itinerary_id=itin.id, alert_id=aid, sent_at=now))
        db.session.commit()
        sent += 1
    return sent
