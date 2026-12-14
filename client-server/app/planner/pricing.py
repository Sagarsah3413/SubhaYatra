"""Price ranges (NPR, per person) built from the dated reference tables.

A range is a (lo, hi) tuple of whole rupees. Nothing here invents a single
precise price: callers show the range, and `mid` only feeds the legacy
numeric fields kept for older clients.
"""

import math

from . import reference as ref

TERAI_DISTRICTS = {
    "bara", "parsa", "chitwan", "nawalparasi", "nawalpur", "parasi", "rupandehi", "kapilvastu", "dang",
    "banke", "bardiya", "kailali", "kanchanpur", "jhapa", "morang", "sunsari", "saptari", "siraha",
    "dhanusha", "mahottari", "sarlahi", "rautahat",
}
CITY_DISTRICTS = {"kathmandu", "lalitpur", "bhaktapur", "kaski"}
CITY_HUBS = {"kathmandu", "pokhara"}
TERAI_HUBS = {"chitwan", "lumbini", "biratnagar", "bhadrapur", "nepalgunj", "dhangadhi"}
# Fallback road fare per km when a route is not in the reference table.
FALLBACK_PER_KM = {"budget": (3, 6), "mid": (4, 8), "luxury": (8, 16)}


def add(*ranges):
    return (sum(r[0] for r in ranges), sum(r[1] for r in ranges))


def scale(r, k):
    return (int(round(r[0] * k)), int(round(r[1] * k)))


def mid(r):
    """Midpoint rounded to the nearest NPR 500, for legacy numeric fields."""
    return int(round((r[0] + r[1]) / 2 / 500.0)) * 500


def zone(place):
    """Price zone off-trek: city, terai, rural (village homestays) or hill."""
    key, district = place.get("key"), (place.get("district") or "").lower()
    if key in TERAI_HUBS or district in TERAI_DISTRICTS:
        return "terai"
    if key in CITY_HUBS or district in CITY_DISTRICTS or place.get("category") == "Urban & Modern Attractions":
        return "city"
    if place.get("category") == "Village & Rural Tourism":
        return "rural"
    return "hill"


def _band(alt_m):
    return next(b for b in ref.TEAHOUSE if alt_m <= b["max_alt"])


def _per_person_room(room, travellers):
    n = max(1, int(travellers))
    rooms = math.ceil(n / 2)
    return (room[0] * rooms // n, room[1] * rooms // n)


def stay(place, tier, travellers, alt_m=None):
    """Per person per night. Teahouse rates when a sleeping altitude is given."""
    if alt_m is not None:
        rooms = _band(alt_m)["room"]
        room = rooms.get(tier) or rooms["mid"]
    else:
        room = ref.LODGING[zone(place)][tier]
    return _per_person_room(room, travellers)


def food(place, tier, alt_m=None):
    """Meals per person per day."""
    if alt_m is not None:
        return _band(alt_m)["meals_day"]
    return ref.FOOD_DAY[zone(place)][tier]


def local(place, tier):
    """Local transport and entry tickets per person on a sightseeing day."""
    return ref.LOCAL_DAY[zone(place)][tier]


def fare(leg, group, tier, travellers):
    """Per-person fare for a leg with a known `route_key`, else None."""
    key = leg.get("route_key")
    if not key:
        return None
    if "flight" in (leg.get("mode") or "").lower() and key in ref.FLIGHTS:
        f = ref.FLIGHTS[key]
        return scale(f["foreign_usd"], ref.USD_NPR) if group == "foreign" else f["nepali_npr"]
    road = ref.ROAD.get(key)
    if not road:
        return None
    r = road.get("premium_fare_npr") if tier == "luxury" and road.get("premium_fare_npr") else road["fare_npr"]
    if road["per"] == "vehicle":
        n = max(1, int(travellers))
        return (r[0] // n, r[1] // n)
    return r


def fallback_fare(leg, tier, group="foreign"):
    """Rough per-person fare for routes not in the table: a flight from the
    spread of listed mountain flights, else a road fare from distance."""
    if "flight" in (leg.get("mode") or "").lower():
        f = ref.FALLBACK_FLIGHT
        return scale(f["foreign_usd"], ref.USD_NPR) if group == "foreign" else f["nepali_npr"]
    km = leg.get("km") or 60
    lo, hi = FALLBACK_PER_KM.get(tier, FALLBACK_PER_KM["mid"])
    return (max(200, int(km * lo) // 50 * 50), max(400, int(km * hi) // 50 * 50))


def guide(days, travellers):
    """Licensed guide for `days`, split per person."""
    return scale(ref.GUIDE_DAY, days / max(1, int(travellers)))


def porter(days, travellers):
    """One porter per two travellers for `days`, split per person."""
    n = max(1, int(travellers))
    porters = math.ceil(n / 2)
    return (ref.PORTER_DAY[0] * days * porters // n, ref.PORTER_DAY[1] * days * porters // n)


def source(source_id):
    s = ref.SOURCES[source_id]
    return {"id": source_id, "title": s["title"], "url": s["url"]}


def typical_prices(place):
    """Typical mid-range room and meal ranges for the area around a place."""
    z = zone(place)
    return {
        "stay_night": ref.LODGING[z]["mid"],
        "meal": scale(ref.FOOD_DAY[z]["mid"], 1 / 3),
        "meal_source": source(ref.FOOD_SOURCE[z]),
        "zone": z,
        "checked": ref.CHECKED,
        "source": source(ref.LODGING_SOURCE[z]),
        "confidence": "low" if ref.LODGING_SOURCE[z] == "estimate" else None,
    }
