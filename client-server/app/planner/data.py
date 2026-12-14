"""Planner data: destinations joined from the normalized facets JSON and the raw
dataset CSV (activities, hotels, restaurants, transport text), plus the travel
hubs trips start from and connect through.

`destination_id` in the dataset equals `Place.id` in the DB, so ids coming from
the frontend's place list can be looked up here directly.
"""

import csv
import os
from functools import lru_cache

from .. import facets

_CSV_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..",
    "datasets", "dataset_with_all_image_path.csv",
)

# Hubs: cities with bus parks and/or airports that long-distance legs run
# between. `airport` marks a scheduled domestic airport.
HUBS = {
    "kathmandu":  {"key": "kathmandu",  "name": "Kathmandu",  "lat": 27.7172, "lon": 85.3240, "airport": True},
    "pokhara":    {"key": "pokhara",    "name": "Pokhara",    "lat": 28.2096, "lon": 83.9856, "airport": True},
    "chitwan":    {"key": "chitwan",    "name": "Chitwan (Sauraha)", "lat": 27.5785, "lon": 84.4985, "airport": True},
    "lumbini":    {"key": "lumbini",    "name": "Lumbini / Bhairahawa", "lat": 27.4840, "lon": 83.2760, "airport": True},
    "biratnagar": {"key": "biratnagar", "name": "Biratnagar", "lat": 26.4525, "lon": 87.2718, "airport": True},
    "bhadrapur":  {"key": "bhadrapur",  "name": "Bhadrapur",  "lat": 26.5446, "lon": 88.0794, "airport": True},
    "nepalgunj":  {"key": "nepalgunj",  "name": "Nepalgunj",  "lat": 28.0500, "lon": 81.6167, "airport": True},
    "dhangadhi":  {"key": "dhangadhi",  "name": "Dhangadhi",  "lat": 28.6833, "lon": 80.6000, "airport": True},
}
for _h in HUBS.values():
    _h.update(access_type="Road", district="", id=None, province="",
              category="Urban & Modern Attractions", season_months=[], difficulty=None,
              description="", transportation="", activities=[], tags=[],
              hotels=[], restaurants=[])

_EMPTY = {"", "no", "none", "n/a", "na", "-"}


def _clean(value):
    value = (value or "").strip()
    return "" if value.lower() in _EMPTY else value


def _split(value):
    return [s.strip() for s in (value or "").split(",") if s.strip()]


@lru_cache(maxsize=1)
def _csv_rows():
    path = os.path.abspath(_CSV_PATH)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        return {(r.get("destination_id") or "").strip(): r for r in csv.DictReader(fh)}


def _venues(row, prefix, price_key):
    out = []
    for i in (1, 2, 3):
        name = _clean(row.get(f"{prefix}_name_{i}"))
        if name:
            price = _clean(row.get(f"{price_key}_{i}")).replace("�", "-")
            out.append({"name": name, "price": price or None})
    return out


@lru_cache(maxsize=1)
def _district_centroids():
    """Mean verified coordinate per district: a fallback for unverified pins."""
    sums = {}
    for rec in facets.all_facets():
        if rec.get("coord_status") != "verified":
            continue
        d = rec.get("district")
        s = sums.setdefault(d, [0.0, 0.0, 0])
        s[0] += rec["latitude"]
        s[1] += rec["longitude"]
        s[2] += 1
    return {d: (a / n, b / n) for d, (a, b, n) in sums.items() if n}


def _build(rec):
    row = _csv_rows().get(str(rec.get("destination_id")), {})
    lat, lon = rec.get("latitude"), rec.get("longitude")
    if rec.get("coord_status") != "verified":
        lat, lon = _district_centroids().get(rec.get("district"), (None, None))
    return {
        "id": int(rec["destination_id"]),
        "name": (rec.get("destination") or "").title(),
        "district": rec.get("district") or "",
        "province": rec.get("province_name") or "",
        "category": rec.get("category") or "",
        "season_months": rec.get("season_months") or [],
        "difficulty": rec.get("difficulty"),
        "access_type": rec.get("access_type") or "Road",
        "lat": lat,
        "lon": lon,
        "description": rec.get("description") or "",
        "transportation": rec.get("transportation") or "",
        "activities": _split(row.get("activities")),
        "tags": _split(row.get("tags")),
        "hotels": _venues(row, "hotel", "hotel_price"),
        "restaurants": _venues(row, "restaurant", "restaurant_price_range"),
    }


@lru_cache(maxsize=1)
def _index():
    out = {}
    for rec in facets.all_facets():
        try:
            out[int(rec["destination_id"])] = _build(rec)
        except (KeyError, TypeError, ValueError):
            continue
    return out


def get_place(pid):
    """Planner record for a destination id, or None if unknown/invalid."""
    try:
        return _index().get(int(pid))
    except (TypeError, ValueError):
        return None


def all_places():
    return list(_index().values())
