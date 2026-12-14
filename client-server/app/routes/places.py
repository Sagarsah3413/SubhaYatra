"""
Places routes — CRUD + Cloudinary image upload + moderation.
"""

import json
from flask import Blueprint, request, jsonify
from ..database import db
from ..models import Place, Hotel, Restaurant, Event
from ..cloudinary_helper import upload_multiple
from ..auth import admin_required, get_verified_clerk_id
from .. import facets, web_images

places_bp = Blueprint('places', __name__)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _collect_images(files_dict, content_type):
    """Upload all images from request.files to Cloudinary, return URL list."""
    files = [f for key, f in sorted(files_dict.items()) if f and f.filename]
    return upload_multiple(files, content_type)


def _cover(urls, index=0):
    """Pick cover image URL from list."""
    if not urls:
        return None
    return urls[index] if index < len(urls) else urls[0]


# ── Public endpoints ──────────────────────────────────────────────────────────

@places_bp.route('/places', methods=['GET'])
def list_places():
    page       = request.args.get('page', 1, type=int)
    limit_arg  = request.args.get('limit', '20')
    status     = request.args.get('status', 'approved')
    place_type = request.args.get('type')
    province   = request.args.get('province')
    difficulty = request.args.get('difficulty')
    search     = request.args.get('search')

    q = Place.query
    if status != 'all':
        q = q.filter(Place.status == status)
    if place_type:
        q = q.filter(Place.type.ilike(f'%{place_type}%'))
    if province:
        q = q.filter(Place.province == province)
    if difficulty:
        q = q.filter(Place.difficulty_level.ilike(f'%{difficulty}%'))
    if search:
        q = q.filter(
            Place.name.ilike(f'%{search}%') |
            Place.description.ilike(f'%{search}%') |
            Place.tags.ilike(f'%{search}%')
        )

    total = q.count()

    if limit_arg.lower() == 'all':
        places = q.order_by(Place.id.desc()).all()
        limit  = total
        pages  = 1
    else:
        limit  = int(limit_arg)
        places = q.order_by(Place.id.desc()).offset((page - 1) * limit).limit(limit).all()
        pages  = (total + limit - 1) // limit

    return jsonify({'places': [p.to_dict() for p in places],
                    'total': total, 'page': page, 'limit': limit, 'pages': pages})


def _destination_image_url(image_url):
    """Map a stored dataset image path to the /api/images/destinations/ route."""
    if not image_url:
        return None
    if image_url.startswith(('http://', 'https://')):
        return image_url
    from urllib.parse import quote
    rel = image_url.replace('\\', '/').lstrip('/')
    for prefix in ('datasets/', 'destination_images/'):
        if rel.startswith(prefix):
            rel = rel[len(prefix):]
    return f"/api/images/destinations/{quote(rel)}"


@places_bp.route('/places/<int:place_id>/similar', methods=['GET'])
def similar_places(place_id):
    """
    GET /api/places/<id>/similar?limit=6 — rule-based related destinations.

    Ranked by shared location, then province, then type (approved places
    only). Replaces the unregistered pickle-based similar_places module.
    """
    place = Place.query.get_or_404(place_id)
    limit = min(max(request.args.get('limit', 6, type=int), 1), 12)

    picked, seen = [], {place_id}
    criteria = []
    if place.location:
        criteria.append(('same_location', Place.location.ilike(f"%{place.location}%")))
    if place.province:
        criteria.append(('same_province', Place.province == place.province))
    if place.type:
        criteria.append(('same_type', Place.type == place.type))

    for reason, condition in criteria:
        if len(picked) >= limit:
            break
        rows = (Place.query
                .filter(condition, Place.status == 'approved', ~Place.id.in_(seen))
                .order_by(Place.rating.desc().nullslast(), Place.id)
                .limit(limit - len(picked)).all())
        for row in rows:
            seen.add(row.id)
            desc = row.description or ''
            picked.append({
                'id': row.id,
                'name': row.name,
                'location': row.location,
                'province': row.province,
                'type': row.type,
                'description': desc[:200] + '...' if len(desc) > 200 else desc,
                'rating': row.rating,
                'image': (web_images.get(row.id) or {}).get('card_url') or _destination_image_url(row.image_url),
                'web_image': web_images.get(row.id),
                'match_reason': reason,
            })

    return jsonify({'success': True, 'place_id': place_id,
                    'similar_places': picked, 'count': len(picked)})


def _typical_prices(place):
    """Typical room and meal ranges for the area (dated, sourced). Shown in
    place of the dataset's per-venue price strings, which are placeholders."""
    from ..planner import data as planner_data, pricing
    info = planner_data.get_place(place.id) or {
        'name': place.name, 'district': (place.location or '').lower(), 'category': place.type}
    return pricing.typical_prices(info)


@places_bp.route('/places/<int:place_id>', methods=['GET'])
def get_place(place_id):
    place = Place.query.get_or_404(place_id)
    data  = place.to_dict()
    data['hotels']      = [h.to_dict() for h in place.hotels]
    data['restaurants'] = [r.to_dict() for r in place.restaurants]
    data['typical_prices'] = _typical_prices(place)
    data['events']      = [{'id': e.id, 'name': e.name, 'venue': e.venue,
                             'month_season': e.month_season, 'event_type': e.event_type,
                             'description': e.description} for e in place.events]

    # Track view — resolve user_name from local users table
    try:
        from ..models import PlaceView, User as UserModel
        clerk_id  = get_verified_clerk_id()
        user_name = None
        if clerk_id:
            u = UserModel.query.filter_by(clerk_id=clerk_id).first()
            user_name = u.name if u else request.headers.get('X-Clerk-User-Name', '')
        db.session.add(PlaceView(clerk_id=clerk_id, user_name=user_name, place_name=place.name))
        db.session.commit()
    except Exception:
        db.session.rollback()

    return jsonify(data)


@places_bp.route('/places/featured', methods=['GET'])
def featured_places():
    limit  = request.args.get('limit', 6, type=int)
    places = Place.query.filter(Place.status == 'approved')\
                        .order_by(Place.rating.desc().nullslast())\
                        .limit(limit).all()
    return jsonify([p.to_dict() for p in places])


@places_bp.route('/places/categories', methods=['GET'])
def place_categories():
    rows = db.session.query(Place.type).distinct().all()
    return jsonify([r[0] for r in rows if r[0]])


@places_bp.route('/places/provinces', methods=['GET'])
def place_provinces():
    rows = db.session.query(Place.province).distinct().all()
    return jsonify([r[0] for r in rows if r[0]])


@places_bp.route('/places/search', methods=['GET'])
def search_places():
    from sqlalchemy import case
    q_text   = request.args.get('q', '')
    category = request.args.get('category')
    if not q_text:
        return jsonify({'error': 'Search query required'}), 400

    relevance = case(
        (Place.name.ilike(q_text),           100),
        (Place.name.ilike(f'{q_text}%'),      90),
        (Place.name.ilike(f'%{q_text}%'),     80),
        (Place.location.ilike(f'%{q_text}%'), 70),
        (Place.tags.ilike(f'%{q_text}%'),     60),
        (Place.description.ilike(f'%{q_text}%'), 40),
        else_=0
    ).label('relevance')

    q = db.session.query(Place, relevance).filter(
        Place.name.ilike(f'%{q_text}%') |
        Place.description.ilike(f'%{q_text}%') |
        Place.tags.ilike(f'%{q_text}%') |
        Place.location.ilike(f'%{q_text}%')
    )
    if category:
        q = q.filter(Place.type.ilike(f'%{category}%'))

    rows    = q.order_by(relevance.desc()).all()
    results = [p.to_dict() for p, _ in rows]
    return jsonify({'query': q_text, 'results': results, 'count': len(results)})


# ── Destination facets: constraint-aware explore (additive; derived dataset) ────

@places_bp.route('/places/explore', methods=['GET'])
def explore_places():
    """
    Filter destinations by normalized facets with AND logic:
      month      : 1-12  (destination's best-season months must include it)
      difficulty : Easy | Moderate | Hard
      province   : Koshi | Madhesh | Bagmati | Gandaki | Lumbini | Karnali | Sudurpashchim
      access     : Road | Road+Hike | Trek | Fly-in
    Plus pagination: page (>=1), limit (1-100). All filters optional; missing data never matches.
    Coordinates are only returned for verified records (map_pin_allowed flags this).

    This is a NEW, additive endpoint backed by the derived facets dataset. It does not change the
    existing /api/places endpoints or the Place DB model.
    """
    raw_month = request.args.get('month')
    try:
        month = int(raw_month) if raw_month not in (None, '') else None
    except ValueError:
        return jsonify({'error': "month must be an integer 1-12"}), 400

    difficulty = request.args.get('difficulty') or None
    province   = request.args.get('province') or None
    access     = request.args.get('access') or None

    try:
        page  = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 20))
    except ValueError:
        return jsonify({'error': "page and limit must be integers"}), 400

    try:
        results, meta = facets.filter_facets(
            month=month, difficulty=difficulty, province=province,
            access=access, page=page, limit=limit,
            q=(request.args.get('q') or '').strip()[:80] or None,
        )
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

    return jsonify({'destinations': results, **meta})


@places_bp.route('/places/explore/highlights', methods=['GET'])
def explore_highlights():
    """Home page: best in-season place per province + in-season counts per access type."""
    try:
        month = int(request.args.get('month', ''))
        count = int(request.args.get('count', 5))
        return jsonify(facets.highlights(month, count))
    except ValueError as e:
        return jsonify({'error': str(e) if 'must' in str(e) else 'month must be an integer 1-12'}), 400


@places_bp.route('/places/explore/provinces', methods=['GET'])
def explore_provinces():
    """Province guide: per-province place counts, month coverage, access mix and top places."""
    try:
        top = int(request.args.get('top', 4))
        return jsonify(facets.province_overview(top))
    except ValueError as e:
        return jsonify({'error': str(e) if 'must' in str(e) else 'top must be an integer 1-12'}), 400


@places_bp.route('/places/photo-credits', methods=['GET'])
def photo_credits():
    """Author, licence and source for every mapped Wikimedia Commons photo."""
    names = {str(pid): name for pid, name in db.session.query(Place.id, Place.name).all()}
    credits = [{'place_id': pid, 'place_name': names.get(pid), **rec}
               for pid, rec in web_images.all_credits() if pid in names]
    credits.sort(key=lambda c: (c['place_name'] or '').lower())
    return jsonify({'credits': credits, 'count': len(credits)})


@places_bp.route('/places/explore/options', methods=['GET'])
def explore_options():
    """Valid filter values plus per-value availability counts (coverage) from the derived data."""
    return jsonify(facets.filter_options())


@places_bp.route('/details/<string:item_type>/<path:item_name>', methods=['GET'])
def get_details_by_name(item_type, item_name):
    """
    Fetch full details for a place/hotel/restaurant by type + name.
    Used by the detail page when navigating from search results.
    """
    from urllib.parse import unquote
    item_name = unquote(item_name)
    t = item_type.lower()

    if t in ('place', 'places'):
        obj = Place.query.filter(
            Place.name.ilike(item_name), Place.status == 'approved'
        ).first()
        if not obj:
            obj = Place.query.filter(
                Place.name.ilike(f'%{item_name}%'), Place.status == 'approved'
            ).first()
        if not obj:
            return jsonify({'error': 'Place not found'}), 404
        data = obj.to_dict()
        data['_type'] = 'place'
        data['hotels'] = [h.to_dict() for h in obj.hotels[:6]]
        data['restaurants'] = [r.to_dict() for r in obj.restaurants[:6]]
        # track view
        try:
            clerk_id  = get_verified_clerk_id()
            user_name = None
            if clerk_id:
                from ..models import PlaceView, User as UserModel
                u = UserModel.query.filter_by(clerk_id=clerk_id).first()
                user_name = u.name if u else request.headers.get('X-Clerk-User-Name', '')
            else:
                from ..models import PlaceView
            db.session.add(PlaceView(clerk_id=clerk_id, user_name=user_name, place_name=obj.name))
            db.session.commit()
        except Exception:
            db.session.rollback()
        return jsonify(data)

    elif t in ('hotel', 'hotels'):
        obj = Hotel.query.filter(
            Hotel.name.ilike(item_name), Hotel.status == 'approved'
        ).first()
        if not obj:
            obj = Hotel.query.filter(
                Hotel.name.ilike(f'%{item_name}%'), Hotel.status == 'approved'
            ).first()
        if not obj:
            return jsonify({'error': 'Hotel not found'}), 404
        data = obj.to_dict()
        data['_type'] = 'hotel'
        if obj.place:
            data['place'] = obj.place.to_dict()
        return jsonify(data)

    elif t in ('restaurant', 'restaurants'):
        obj = Restaurant.query.filter(
            Restaurant.name.ilike(item_name), Restaurant.status == 'approved'
        ).first()
        if not obj:
            obj = Restaurant.query.filter(
                Restaurant.name.ilike(f'%{item_name}%'), Restaurant.status == 'approved'
            ).first()
        if not obj:
            return jsonify({'error': 'Restaurant not found'}), 404
        data = obj.to_dict()
        data['_type'] = 'restaurant'
        if obj.place:
            data['place'] = obj.place.to_dict()
        return jsonify(data)

    return jsonify({'error': 'Invalid type'}), 400




@places_bp.route('/places', methods=['POST'])
def submit_place():
    """
    Accepts multipart/form-data.
    submission_type: place | hotel | restaurant
    Images uploaded to Cloudinary automatically.
    Clerk user info read from custom headers set by frontend.
    """
    clerk_id   = get_verified_clerk_id()
    user_name  = request.headers.get('X-Clerk-User-Name')
    sub_type   = request.form.get('submission_type', 'place')
    name       = request.form.get('name')

    if not name:
        return jsonify({'error': 'Name is required'}), 400

    image_urls = _collect_images(request.files, sub_type)
    cover      = _cover(image_urls, int(request.form.get('cover_index', 0)))
    images_json= json.dumps(image_urls) if image_urls else None

    common = dict(
        name        = name,
        location    = request.form.get('location'),
        description = request.form.get('description'),
        tags        = request.form.get('tags'),
        image_url   = cover,
        all_images  = images_json,
        clerk_id    = clerk_id,
        user_name   = user_name,
        source      = 'user_submission',
        status      = 'pending',
    )

    try:
        if sub_type == 'hotel':
            obj = Hotel(**common,
                        rating      = float(request.form.get('rating') or 0) or None,
                        price_range = request.form.get('price_range', 'Mid-range'))
        elif sub_type == 'restaurant':
            obj = Restaurant(**common,
                             rating      = float(request.form.get('rating') or 0) or None,
                             price_range = request.form.get('price_level', 'Moderate'),
                             cuisine     = request.form.get('cuisine'))
        else:
            obj = Place(**common,
                        type     = request.form.get('type'),
                        province = request.form.get('province'))

        db.session.add(obj)
        db.session.commit()
        return jsonify({'success': True, 'id': obj.id,
                        'status': 'pending', 'type': sub_type}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ── Admin moderation ──────────────────────────────────────────────────────────

def _moderate(model, record_id, new_status, admin_action):
    """Generic approve/reject helper."""
    from ..models import Admin
    record = model.query.get_or_404(record_id)
    record.status = new_status

    # Audit trail lives on the Admin row (same as routes/admin.py `_log`).
    admin = Admin.query.get(request.current_user.get('user_id'))
    if admin:
        admin.log_action(admin_action, target_type=model.__tablename__,
                         target_id=record_id)
    db.session.commit()
    return jsonify({'success': True, 'status': new_status})


@places_bp.route('/places/<int:pid>/approve', methods=['POST'])
@admin_required
def approve_place(pid):
    return _moderate(Place, pid, 'approved', 'approve_place')


@places_bp.route('/places/<int:pid>/reject', methods=['POST'])
@admin_required
def reject_place(pid):
    return _moderate(Place, pid, 'rejected', 'reject_place')


@places_bp.route('/places/<int:pid>', methods=['DELETE'])
@admin_required
def delete_place(pid):
    place = Place.query.get_or_404(pid)
    db.session.delete(place)
    db.session.commit()
    return jsonify({'success': True})
