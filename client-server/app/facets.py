"""
Destination facets — read-only in-memory index.

Loads the APPROVED derived facets from
`client-server/datasets/derived/destination_facets.json` (produced by the normalization stage)
and exposes constraint-aware filtering (month / difficulty / province / access) with AND logic.

Deliberately additive and non-invasive:
  - Does NOT touch the Place DB model, the seed process, or any existing endpoint.
  - Does NOT compute budget, route, popularity, or safety.
  - Missing/unresolved facet values never match a filter (null != match).
  - Only `coord_status == "verified"` coordinates are exposed for map pins.

The dataset is small (~1,057 rows); a loaded list + simple scans are more than fast enough and
avoid any schema migration.
"""

import json
import os
from functools import lru_cache

from . import web_images

_FACETS_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..",
    "datasets", "derived", "destination_facets.json",
)

# Allowed enum values for validation (source of truth = normalization stage).
VALID_DIFFICULTY = {"Easy", "Moderate", "Hard"}
VALID_ACCESS = {"Road", "Road+Hike", "Trek", "Fly-in"}
VALID_PROVINCES = {"Koshi", "Madhesh", "Bagmati", "Gandaki", "Lumbini", "Karnali", "Sudurpashchim"}


@lru_cache(maxsize=1)
def _load():
    """Load and cache the facets JSON once. Returns [] if the file is absent."""
    path = os.path.abspath(_FACETS_PATH)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def all_facets():
    """Return the full list of facet records (cached, read-only)."""
    return _load()


def _public_record(rec):
    """
    Project a facet record to the public API shape.

    Coordinates are only populated when verified; otherwise null, and `map_pin_allowed`
    tells the client whether a pin may be shown.
    """
    verified = rec.get("coord_status") == "verified"
    web = web_images.get(rec.get("destination_id"))
    return {
        "id": rec.get("destination_id"),
        "name": rec.get("destination"),
        "province": rec.get("province_name"),
        "province_code": rec.get("province_code"),
        "district": rec.get("district"),
        "category": rec.get("category"),
        "season_months": rec.get("season_months"),          # list[int] | null
        "season_status": rec.get("season_status"),
        "season_note": rec.get("season_note"),
        "difficulty": rec.get("difficulty"),                 # Easy|Moderate|Hard | null
        "permit_hint": rec.get("permit_hint", False),
        "access_type": rec.get("access_type"),               # primary enum | null
        "primary_access": rec.get("primary_access"),
        "access_modes": rec.get("access_modes", []),
        "access_confidence": rec.get("access_confidence"),   # high|medium|low | null
        "coord_status": rec.get("coord_status"),
        "latitude": rec.get("latitude") if verified else None,
        "longitude": rec.get("longitude") if verified else None,
        "map_pin_allowed": verified,
        "description": rec.get("description"),
        # A mapped high-res Commons photo wins over the small bundled dataset photo.
        "image_path": (web or {}).get("card_url") or rec.get("image_path"),
        "web_image": web,
    }


def _matches(rec, month, difficulty, province, access):
    """
    AND-logic match. A record matches ONLY when it has a real, non-null value for each
    requested facet. Missing/unresolved data never matches.
    """
    if month is not None:
        months = rec.get("season_months")
        if not months or month not in months:
            return False
    if difficulty is not None:
        if rec.get("difficulty") != difficulty:
            return False
    if province is not None:
        if rec.get("province_name") != province:
            return False
    if access is not None:
        # Match against the full set of detected modes (not just the primary),
        # so "Road" matches a Road+Hike destination's Road component too.
        modes = set(rec.get("access_modes") or [])
        primary = rec.get("primary_access")
        if primary:
            modes.add(primary)
        if not modes or access not in modes:
            return False
    return True


def filter_facets(month=None, difficulty=None, province=None, access=None,
                  page=1, limit=20, q=None):
    """
    Filter facets with AND logic and paginate.

    Returns (results, meta). Raises ValueError on invalid parameters so the route can
    return a clean 400.
    """
    # ── Validation ──────────────────────────────────────────────────────────
    if month is not None:
        if not (1 <= month <= 12):
            raise ValueError("month must be an integer between 1 and 12")
    if difficulty is not None and difficulty not in VALID_DIFFICULTY:
        raise ValueError(f"difficulty must be one of {sorted(VALID_DIFFICULTY)}")
    if province is not None and province not in VALID_PROVINCES:
        raise ValueError(f"province must be one of {sorted(VALID_PROVINCES)}")
    if access is not None and access not in VALID_ACCESS:
        raise ValueError(f"access must be one of {sorted(VALID_ACCESS)}")
    if page < 1:
        raise ValueError("page must be >= 1")
    if not (1 <= limit <= 100):
        raise ValueError("limit must be between 1 and 100")

    matched = [r for r in _load() if _matches(r, month, difficulty, province, access)]
    if q:
        needle = q.strip().lower()
        matched = [r for r in matched if needle in (r.get("destination") or "").lower()]
    total = len(matched)
    pages = (total + limit - 1) // limit if total else 0
    start = (page - 1) * limit
    page_items = matched[start:start + limit]

    meta = {
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages,
        "filters": {
            "month": month, "difficulty": difficulty,
            "province": province, "access": access, "q": q,
        },
    }
    return [_public_record(r) for r in page_items], meta


# Provinces in a fixed order so highlights stay stable between requests.
_PROVINCE_ORDER = ["Koshi", "Madhesh", "Bagmati", "Gandaki", "Lumbini", "Karnali", "Sudurpashchim"]
_ACCESS_ORDER = ["Road", "Road+Hike", "Trek", "Fly-in"]


# Editorially chosen, widely known destinations (carried over from the former
# home-page shelves, plus one or two per province that had none).
FEATURED_IDS = {
    "1", "31",                                    # Koshi: Everest, Ilam
    "313",                                         # Madhesh: Janakpur Dham
    "462", "461", "465", "464", "440", "432", "431",  # Bagmati: Chitwan, temples, Durbar Squares
    "429", "428", "438", "415", "454", "494",
    "783", "800", "785",                           # Gandaki: Pokhara, Lo Manthang, Ghandruk
    "862", "860", "828",                           # Lumbini: Lumbini, Bardiya, Tansen
    "962", "964",                                  # Karnali: Rara, Shey Phoksundo
    "1027", "1028",                                # Sudurpashchim: Shuklaphanta, Khaptad
}


def _highlight_score(rec):
    """Higher is a better showcase: well known, a high-res photo, trustworthy data."""
    score = 0
    if str(rec.get("destination_id")) in FEATURED_IDS:
        score += 200
    if web_images.get(rec.get("destination_id")):
        score += 100
    if rec.get("access_confidence") == "high":
        score += 10
    elif rec.get("access_confidence") == "medium":
        score += 5
    if rec.get("coord_status") == "verified":
        score += 5
    if len(rec.get("description") or "") > 120:
        score += 5
    if not rec.get("image_path") and not web_images.get(rec.get("destination_id")):
        score -= 300  # a tile with no photo is never a good showcase, however famous
    return score


def highlights(month, count=5):
    """
    Home-page picks for a month: the best in-season place from each province
    (at most `count`, best-scored provinces first), plus how many in-season places
    each access type has. Raises ValueError for a bad month.
    """
    if not (1 <= month <= 12):
        raise ValueError("month must be an integer between 1 and 12")
    if not (1 <= count <= 7):
        raise ValueError("count must be between 1 and 7")

    in_season = [r for r in _load() if _matches(r, month, None, None, None)]

    best = {}
    for idx, rec in enumerate(in_season):
        prov = rec.get("province_name")
        if prov not in VALID_PROVINCES:
            continue
        # Ties keep dataset order (earlier rows are the better-known places).
        key = (_highlight_score(rec), -idx)
        if prov not in best or key > best[prov][0]:
            best[prov] = (key, rec)
    ranked = sorted(best.values(), key=lambda kv: (-kv[0][0], _PROVINCE_ORDER.index(kv[1]["province_name"])))
    picks = [_public_record(rec) for _, rec in ranked[:count]]
    # The first pick fills the large feature tile: lead with one that has a
    # high-res photo when any does, so the biggest tile is never a blurry one.
    lead = next((i for i, p in enumerate(picks) if p.get("web_image")), 0)
    picks.insert(0, picks.pop(lead))

    access_counts = {a: sum(1 for r in in_season if _matches(r, None, None, None, a)) for a in _ACCESS_ORDER}
    return {"month": month, "total": len(in_season), "picks": picks, "access_counts": access_counts}


def province_overview(top=4):
    """
    Province guide: for each province, how many places it has, how many are in
    season in each month, how they are reached, and its `top` best showcase
    places (same scoring as the home highlights, all year).
    """
    if not (1 <= top <= 12):
        raise ValueError("top must be between 1 and 12")

    data = _load()
    out = []
    for prov in _PROVINCE_ORDER:
        rows = [(idx, r) for idx, r in enumerate(data) if r.get("province_name") == prov]
        ranked = sorted(rows, key=lambda ir: (-_highlight_score(ir[1]), ir[0]))
        out.append({
            "province": prov,
            "total": len(rows),
            "month_counts": [sum(1 for _, r in rows if _matches(r, m, None, None, None)) for m in range(1, 13)],
            "access_counts": {a: sum(1 for _, r in rows if _matches(r, None, None, None, a)) for a in _ACCESS_ORDER},
            "places": [_public_record(r) for _, r in ranked[:top]],
        })
    return {"provinces": out}


def filter_options():
    """Return the valid filter values + per-value availability counts (coverage)."""
    data = _load()
    prov = {p: 0 for p in VALID_PROVINCES}
    diff = {d: 0 for d in VALID_DIFFICULTY}
    acc = {a: 0 for a in VALID_ACCESS}
    month = {m: 0 for m in range(1, 13)}
    for r in data:
        if r.get("province_name") in prov:
            prov[r["province_name"]] += 1
        if r.get("difficulty") in diff:
            diff[r["difficulty"]] += 1
        modes = set(r.get("access_modes") or [])
        if r.get("primary_access"):
            modes.add(r["primary_access"])
        for a in modes:
            if a in acc:
                acc[a] += 1
        for m in (r.get("season_months") or []):
            if m in month:
                month[m] += 1
    return {
        "total_destinations": len(data),
        "provinces": prov,
        "difficulties": diff,
        "access_types": acc,
        "months": month,
    }
