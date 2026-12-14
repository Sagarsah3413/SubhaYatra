"""Trusted local help: guides, porters and agencies.

GET   /api/providers?district=&kind=   approved providers, no contact details
POST  /api/providers                    apply (Clerk sign-in); always starts pending, unverified
POST  /api/providers/<id>/contact       reveal contact details and record a referral
GET   /api/admin/providers?status=      moderation list (admin)
PATCH /api/admin/providers/<id>         set status / verified (admin)"""

import hashlib
import os
import re
import threading
import time
from collections import defaultdict, deque
from datetime import datetime

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth import admin_required, clerk_user_required
from ..database import db
from ..models import Itinerary, Provider, Referral

providers_bp = Blueprint("providers", __name__)

KINDS = ("guide", "porter", "agency")
STATUSES = ("pending", "approved", "rejected")
CONTACT_LIMIT = 20          # reveals per IP per hour
WINDOW_S = 3600
PHONE_RE = re.compile(r"^\+?[0-9][0-9\s-]{6,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DISTRICT_RE = re.compile(r"^[a-z][a-z -]{1,40}$")

_hits = defaultdict(deque)
_hits_lock = threading.Lock()


def reset_rate_limit():
    with _hits_lock:
        _hits.clear()


def _client_ip():
    return request.remote_addr or ""  # ProxyFix (app.py) resolves trusted X-Forwarded-For hops


def _ip_hash():
    salt = os.environ.get("JWT_SECRET_KEY", "")
    return hashlib.sha256((salt + "|" + _client_ip()).encode()).hexdigest()


def _rate_limited(key):
    """Sliding one-hour window per hashed IP (per process)."""
    now = time.monotonic()
    with _hits_lock:
        q = _hits[key]
        while q and now - q[0] > WINDOW_S:
            q.popleft()
        if len(q) >= CONTACT_LIMIT:
            return True
        q.append(now)
        return False


def _show_samples():
    return os.environ.get("FLASK_ENV") != "production"


def _bad(msg):
    return jsonify({"error": msg}), 400


@providers_bp.route("/providers", methods=["GET"])
def list_providers():
    kind = (request.args.get("kind") or "").strip().lower()
    district = (request.args.get("district") or "").strip().lower()
    if kind and kind not in KINDS:
        return _bad(f"kind must be one of: {', '.join(KINDS)}.")
    q = Provider.query.filter_by(status="approved")
    if kind:
        q = q.filter_by(kind=kind)
    if not _show_samples():
        q = q.filter_by(is_sample=False)
    rows = q.order_by(Provider.verified.desc(), Provider.name.asc()).limit(500).all()
    if district:
        rows = [p for p in rows if district in p.district_list()]
    return jsonify({"providers": [p.to_public() for p in rows]})


def _clean_text(value, limit):
    return value.strip()[:limit] if isinstance(value, str) and value.strip() else None


@providers_bp.route("/providers", methods=["POST"])
@clerk_user_required
def apply():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad("Send the application as a JSON object.")
    if "verified" in data:
        return _bad("verified is set by our team after checking your licence.")
    name = _clean_text(data.get("name"), 160)
    kind = data.get("kind")
    districts = data.get("districts")
    phone = _clean_text(data.get("phone"), 32)
    email = _clean_text(data.get("email"), 255)
    if not name:
        return _bad("name is required.")
    if kind not in KINDS:
        return _bad(f"kind must be one of: {', '.join(KINDS)}.")
    if not isinstance(districts, list) or not 0 < len(districts) <= 20 \
            or not all(isinstance(d, str) and DISTRICT_RE.match(d.strip().lower()) for d in districts):
        return _bad("districts must be a list of 1 to 20 district names.")
    if not phone or not PHONE_RE.match(phone):
        return _bad("phone must be a phone number, for example +977-9800000000.")
    if email and not EMAIL_RE.match(email):
        return _bad("email is not a valid address.")
    p = Provider(
        name=name, kind=kind, districts=",".join(sorted({d.strip().lower() for d in districts})),
        languages=_clean_text(data.get("languages"), 255) or "", licence_no=_clean_text(data.get("licence_no"), 64),
        phone=phone, email=email, website=_clean_text(data.get("website"), 255),
        price_note=_clean_text(data.get("price_note"), 255), about=_clean_text(data.get("about"), 2000),
        status="pending", verified=False, is_sample=False, clerk_id=request.current_user["user_id"],
    )
    db.session.add(p)
    db.session.commit()
    out = p.to_public()
    out["status"] = p.status
    return jsonify(out), 201


@providers_bp.route("/providers/<int:pid>/contact", methods=["POST"])
def contact(pid):
    ip_hash = _ip_hash()
    if _rate_limited(ip_hash):
        return jsonify({"error": "Too many contact requests. Try again in an hour."}), 429
    p = db.session.get(Provider, pid)
    if not p or p.status != "approved" or (p.is_sample and not _show_samples()):
        return jsonify({"error": "Provider not found."}), 404
    body = request.get_json(silent=True) or {}
    token = body.get("trip_token") if isinstance(body, dict) else None
    token = token[:64] if isinstance(token, str) and re.match(r"^[A-Za-z0-9_-]{1,64}$", token) else ""
    if token and not Itinerary.query.filter_by(share_token=token).first():
        token = ""  # only real trips count, so made-up tokens cannot inflate referrals
    today = datetime.utcnow().date()
    exists = Referral.query.filter_by(provider_id=pid, trip_token=token, ip_hash=ip_hash, day=today).first()
    if not exists:
        try:
            db.session.add(Referral(provider_id=pid, trip_token=token, ip_hash=ip_hash, day=today))
            db.session.commit()
        except IntegrityError:  # a parallel request recorded it first
            db.session.rollback()
    return jsonify(p.to_contact())


@providers_bp.route("/admin/providers", methods=["GET"])
@admin_required
def admin_list():
    status = request.args.get("status")
    q = Provider.query
    if status:
        if status not in STATUSES:
            return _bad(f"status must be one of: {', '.join(STATUSES)}.")
        q = q.filter_by(status=status)
    rows = q.order_by(Provider.created_at.desc()).limit(500).all()
    counts = dict(db.session.query(Referral.provider_id, db.func.count(Referral.id))
                  .group_by(Referral.provider_id).all())
    out = []
    for p in rows:
        d = p.to_admin()
        d["referrals"] = counts.get(p.id, 0)
        out.append(d)
    return jsonify({"providers": out})


@providers_bp.route("/admin/providers/<int:pid>", methods=["PATCH"])
@admin_required
def admin_update(pid):
    p = db.session.get(Provider, pid)
    if not p:
        return jsonify({"error": "Provider not found."}), 404
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad("Send a JSON object.")
    if "status" in data:
        if data["status"] not in STATUSES:
            return _bad(f"status must be one of: {', '.join(STATUSES)}.")
        p.status = data["status"]
    if "verified" in data:
        if not isinstance(data["verified"], bool):
            return _bad("verified must be true or false.")
        if data["verified"] and p.is_sample:
            return _bad("Sample listings can never be verified.")
        p.verified = data["verified"]
    db.session.commit()
    return jsonify(p.to_admin())
