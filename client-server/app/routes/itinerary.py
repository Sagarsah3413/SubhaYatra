"""Itinerary routes — create, read, update, delete trip plans.

End users authenticate with Clerk on the frontend and identify themselves to
the backend via the `X-Clerk-User-Id` header (see `clerk_user_required` in
app/auth.py and the existing users.py / wishlist.py / search.py pattern). All
mutating/listing routes here require that header; a single public itinerary can
still be read anonymously.
"""

import json
import re
import secrets
from datetime import datetime

from flask import Blueprint, request, jsonify
from ..database import db
from ..models import Itinerary, ItineraryItem
from ..auth import clerk_user_required, get_verified_clerk_id
from ..planner import engine as planner
from ..planner import treks as planner_treks

itinerary_bp = Blueprint('itinerary', __name__)

DEFAULT_TITLE = 'My Trip'
MAX_PLAN_BYTES = 200_000
MAX_PLAN_DAYS = 60
TOKEN_RE = re.compile(r'^[A-Za-z0-9_-]{16,64}$')


# ── Helpers ────────────────────────────────────────────────────────────────

def _is_owner(clerk_id):
    """True when the current Clerk user owns the itinerary. Ownership is the
    rule for user-facing routes; admins do not go through this path."""
    user = getattr(request, 'current_user', None) or {}
    return user.get('user_id') == clerk_id


def _parse_date(value):
    """Parse an ISO date/datetime string into a datetime.

    `start_date`/`end_date` are DateTime columns, but clients send ISO strings.
    Returns a datetime on success, or None for empty/unparseable input so a bad
    date never raises. Passes through values that are already datetime.
    """
    if value is None or value == '':
        return None
    if isinstance(value, datetime):
        return value
    try:
        # Tolerate a trailing 'Z' (UTC) which fromisoformat rejects pre-3.11.
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except (ValueError, TypeError):
        return None


def _coerce_int(value, default):
    """Coerce a value to int, falling back to `default` on bad input."""
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def _validate_payload(data):
    """Validate a create/update payload.

    Returns (error_message, status_code) on failure, or (None, None) on success.
    Guards types without ever raising so routes return 400, not 500.
    """
    if 'title' in data and data['title'] is not None:
        if not isinstance(data['title'], str) or not data['title'].strip():
            return 'title must be a non-empty string', 400

    if 'items' in data and not isinstance(data['items'], list):
        return 'items must be a list', 400

    if isinstance(data.get('items'), list):
        for idx, item in enumerate(data['items']):
            if not isinstance(item, dict):
                return f'items[{idx}] must be an object', 400

    if data.get('plan_json') is not None:
        plan = data['plan_json']
        if not isinstance(plan, dict) or not isinstance(plan.get('dailyPlan'), list) \
                or not 0 < len(plan['dailyPlan']) <= MAX_PLAN_DAYS:
            return f'plan_json must be a plan object with 1 to {MAX_PLAN_DAYS} days', 400
        if len(json.dumps(plan)) > MAX_PLAN_BYTES:
            return 'plan_json is too large', 400

    return None, None


def _plan_text(plan):
    return json.dumps(plan) if plan is not None else None


def _new_token():
    return secrets.token_urlsafe(16)


def _build_items(itinerary_id, items_data):
    """Build ItineraryItem objects for an itinerary from request data.

    Shared by create and update. `day_number`/`order_index` are coerced to int
    with sensible defaults so bad values don't blow up the request.
    """
    built = []
    for item_data in items_data or []:
        built.append(ItineraryItem(
            itinerary_id = itinerary_id,
            day_number   = _coerce_int(item_data.get('day_number'), 1),
            place_id     = item_data.get('place_id'),
            place_name   = item_data.get('place_name'),
            activity     = item_data.get('activity'),
            notes        = item_data.get('notes'),
            order_index  = _coerce_int(item_data.get('order_index'), 0),
        ))
    return built


# ── Routes ─────────────────────────────────────────────────────────────────

@itinerary_bp.route('/itineraries/plan', methods=['POST'])
def plan_itinerary():
    """POST /api/itineraries/plan — build a Nepal-aware day-by-day plan.

    Public: planning reads only the bundled destination dataset, never user
    data, and writes nothing. Bad input → 400 {'error': ...}.
    """
    body = request.get_json(silent=True)
    if body is None:
        body = {}
    try:
        return jsonify(planner.build_plan(body))
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400


@itinerary_bp.route('/itineraries/treks', methods=['GET'])
def list_treks():
    """GET /api/itineraries/treks — the curated classic treks the planner knows."""
    return jsonify(planner_treks.summary())


@itinerary_bp.route('/itineraries', methods=['GET'])
@clerk_user_required
def list_itineraries():
    """GET /api/itineraries — list the caller's itineraries (Clerk auth required)."""
    clerk_id = request.current_user['user_id']
    items    = Itinerary.query.filter_by(clerk_id=clerk_id)\
                              .order_by(Itinerary.created_at.desc()).all()
    return jsonify([i.to_dict(owner=True) for i in items])


@itinerary_bp.route('/itineraries', methods=['POST'])
@clerk_user_required
def create_itinerary():
    """POST /api/itineraries — create an itinerary for the caller (Clerk auth required).

    Returns the created itinerary with its items and 201 on success.
    """
    data      = request.get_json(silent=True) or {}
    clerk_id  = request.current_user['user_id']
    user_name = request.headers.get('X-Clerk-User-Name')

    error, status = _validate_payload(data)
    if error:
        return jsonify({'error': 'Invalid input', 'message': error}), status

    title = data.get('title')
    if not isinstance(title, str) or not title.strip():
        title = DEFAULT_TITLE

    try:
        itin = Itinerary(
            clerk_id     = clerk_id,
            user_name    = user_name,
            title        = title,
            description  = data.get('description'),
            start_date   = _parse_date(data.get('start_date')),
            end_date     = _parse_date(data.get('end_date')),
            is_public    = bool(data.get('is_public', False)),
            total_budget = data.get('total_budget'),
            plan_json    = _plan_text(data.get('plan_json')),
            share_token  = _new_token(),
        )
        db.session.add(itin)
        db.session.flush()  # get itin.id before adding items

        for item in _build_items(itin.id, data.get('items', [])):
            db.session.add(item)

        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'error': 'Could not create itinerary'}), 500

    return jsonify(itin.to_dict(owner=True)), 201


@itinerary_bp.route('/itineraries/<int:iid>', methods=['GET'])
def get_itinerary(iid):
    """GET /api/itineraries/<id> — read one itinerary.

    Public itineraries are readable by anyone; private ones require the owner's
    `X-Clerk-User-Id` header. Missing record → 404, non-owner → 403.
    """
    itin = Itinerary.query.get_or_404(iid)
    clerk_id = get_verified_clerk_id()
    is_owner = bool(clerk_id) and clerk_id == itin.clerk_id
    if not itin.is_public and not is_owner:
        return jsonify({'error': 'Access denied'}), 403
    return jsonify(itin.to_dict(owner=is_owner))


@itinerary_bp.route('/itineraries/<int:iid>', methods=['PUT'])
@clerk_user_required
def update_itinerary(iid):
    """PUT /api/itineraries/<id> — update an itinerary (owner only, Clerk auth required).

    Replaces items when `items` is provided. Missing record → 404, non-owner → 403.
    """
    itin = Itinerary.query.get_or_404(iid)
    if not _is_owner(itin.clerk_id):
        return jsonify({'error': 'Access denied'}), 403

    data = request.get_json(silent=True) or {}

    error, status = _validate_payload(data)
    if error:
        return jsonify({'error': 'Invalid input', 'message': error}), status

    try:
        if 'title' in data:
            itin.title = data['title']
        if 'description' in data:
            itin.description = data['description']
        if 'start_date' in data:
            itin.start_date = _parse_date(data['start_date'])
        if 'end_date' in data:
            itin.end_date = _parse_date(data['end_date'])
        if 'is_public' in data:
            itin.is_public = bool(data['is_public'])
        if 'total_budget' in data:
            itin.total_budget = data['total_budget']
        if 'plan_json' in data:
            itin.plan_json = _plan_text(data['plan_json'])
        if not itin.share_token:
            itin.share_token = _new_token()

        if 'items' in data:
            ItineraryItem.query.filter_by(itinerary_id=iid).delete()
            for item in _build_items(iid, data['items']):
                db.session.add(item)

        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'error': 'Could not update itinerary'}), 500

    return jsonify(itin.to_dict(owner=True))


@itinerary_bp.route('/itineraries/<int:iid>', methods=['DELETE'])
@clerk_user_required
def delete_itinerary(iid):
    """DELETE /api/itineraries/<id> — delete an itinerary (owner only, Clerk auth required).

    Missing record → 404, non-owner → 403, success → {'success': True}.
    """
    itin = Itinerary.query.get_or_404(iid)
    if not _is_owner(itin.clerk_id):
        return jsonify({'error': 'Access denied'}), 403

    try:
        db.session.delete(itin)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'error': 'Could not delete itinerary'}), 500

    return jsonify({'success': True})


@itinerary_bp.route('/itineraries/<int:iid>/share-token', methods=['POST'])
@clerk_user_required
def regenerate_share_token(iid):
    """POST /api/itineraries/<id>/share-token — new pack link; the old one stops working."""
    itin = Itinerary.query.get_or_404(iid)
    if not _is_owner(itin.clerk_id):
        return jsonify({'error': 'Access denied'}), 403
    itin.share_token = _new_token()
    db.session.commit()
    return jsonify({'share_token': itin.share_token})


@itinerary_bp.route('/trips/<token>', methods=['GET'])
def trip_pack(token):
    """GET /api/trips/<token> — the printable, offline trip pack. The token is the secret,
    so private trips work too; nothing about the owner is returned."""
    from ..conditions import match, pack, refresh

    if not TOKEN_RE.match(token or ''):
        return jsonify({'error': 'Trip not found'}), 404
    itin = Itinerary.query.filter_by(share_token=token).first()
    plan = itin.plan() if itin else None
    if not plan:
        return jsonify({'error': 'Trip not found'}), 404
    start = itin.start_date.date() if itin.start_date else None
    try:
        refresh.ensure_fresh()
        conditions = match.check_plan(plan, start, datetime.utcnow())
        if conditions['forecast_from']:
            conditions['forecast_from'] = conditions['forecast_from'].isoformat()
    except Exception:  # the pack must still load if live data is unavailable
        db.session.rollback()
        conditions = None
    return jsonify({
        'title': itin.title,
        'start_date': start.isoformat() if start else None,
        'plan': plan,
        'permits': plan.get('permits') or [],
        'packing': pack.packing_list(plan),
        'cash_note': pack.cash_note(plan),
        'emergency': pack.EMERGENCY,
        'conditions': conditions,
    })
