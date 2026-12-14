"""Live road, weather and flight conditions for a plan.

POST /api/conditions/check   {plan | itinerary_id, start_date?}  -> verdicts per leg
GET  /api/conditions/alerts?hours=48                          -> active alerts
GET  /api/conditions/status                                   -> last run per source"""

import json
from datetime import date, datetime, timedelta

from flask import Blueprint, jsonify, request

from ..auth import get_verified_clerk_id
from ..conditions import match, refresh
from ..conditions.models import RoadAlert, SourceRun
from ..database import db
from ..models import Itinerary

conditions_bp = Blueprint("conditions", __name__)
MAX_DAYS = 60


def _bad(msg):
    return jsonify({"error": msg}), 400


def _valid_plan(plan):
    return (isinstance(plan, dict) and isinstance(plan.get("dailyPlan"), list)
            and 0 < len(plan["dailyPlan"]) <= MAX_DAYS
            and all(isinstance(d, dict) for d in plan["dailyPlan"]))


def _plan_from_itinerary(iid):
    itin = db.session.get(Itinerary, iid)
    if not itin or not itin.plan_json:
        return None
    if not itin.is_public:
        if get_verified_clerk_id() != itin.clerk_id:
            return None
    try:
        return json.loads(itin.plan_json)
    except ValueError:
        return None


@conditions_bp.route("/conditions/check", methods=["POST"])
def check():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _bad("Send a JSON object with a plan or an itinerary_id.")
    plan = body.get("plan")
    if plan is None and body.get("itinerary_id") is not None:
        iid = body["itinerary_id"]
        if not isinstance(iid, int) or isinstance(iid, bool):
            return _bad("itinerary_id must be a number.")
        plan = _plan_from_itinerary(iid)
        if plan is None:
            return jsonify({"error": "Trip not found."}), 404
    if not _valid_plan(plan):
        return _bad(f"plan must have a dailyPlan list of 1 to {MAX_DAYS} days.")
    start = None
    if body.get("start_date"):
        try:
            start = date.fromisoformat(str(body["start_date"]))
        except ValueError:
            return _bad("start_date must be a date like 2026-12-20.")
    refresh.ensure_fresh()
    result = match.check_plan(plan, start, datetime.utcnow())
    if result["forecast_from"]:
        result["forecast_from"] = result["forecast_from"].isoformat()
    return jsonify(result)


@conditions_bp.route("/conditions/alerts", methods=["GET"])
def alerts():
    try:
        hours = int(request.args.get("hours", 48))
    except ValueError:
        return _bad("hours must be a whole number.")
    hours = max(1, min(hours, 168))
    now = datetime.utcnow()
    rows = (RoadAlert.query
            .filter(RoadAlert.expires_at > now, RoadAlert.published_at >= now - timedelta(hours=hours))
            .order_by(RoadAlert.published_at.desc()).limit(200).all())
    refresh.ensure_fresh()
    return jsonify({"alerts": [r.to_dict() for r in rows], "hours": hours})


@conditions_bp.route("/conditions/status", methods=["GET"])
def status():
    out = {}
    for name in refresh.SOURCES:
        last = SourceRun.query.filter_by(source=name).order_by(SourceRun.started_at.desc()).first()
        out[name] = last.to_dict() if last else None
    return jsonify({"sources": out})
