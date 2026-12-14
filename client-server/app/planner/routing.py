"""Routing: transfer legs between two points and geographic stop ordering.

Legs between well-known hubs come from a curated table of typical tourist-bus
and flight times. Everything else is estimated from straight-line distance
times a winding-road factor at Nepal's typical average road speed.
"""

import math

from .data import HUBS

ROAD_FACTOR = 1.5        # mountain roads are far longer than the straight line
AVG_SPEED_KMH = 30       # realistic average on Nepali highways incl. stops
HUB_RADIUS_KM = 25       # a place this close to a hub is treated as that hub
DEFAULT_HOURS = 6        # leg with unknown coordinates

# (hub, hub) -> (bus hours, flight hours or None). Typical published times.
CURATED = {
    ("kathmandu", "pokhara"):    (7, 0.5),
    ("kathmandu", "chitwan"):    (5.5, 0.5),
    ("kathmandu", "lumbini"):    (9, 0.5),
    ("kathmandu", "biratnagar"): (11, 0.75),
    ("kathmandu", "bhadrapur"):  (13, 1),
    ("kathmandu", "nepalgunj"):  (13, 1),
    ("kathmandu", "dhangadhi"):  (16, 1.25),
    ("pokhara", "chitwan"):      (5, None),
    ("pokhara", "lumbini"):      (7, None),
    ("chitwan", "lumbini"):      (4, None),
    ("lumbini", "nepalgunj"):    (7, None),
    ("nepalgunj", "dhangadhi"):  (5, None),
    ("biratnagar", "bhadrapur"): (3, None),
}

# Airstrips that serve fly-in destinations, by district, with the hub the
# flight departs from.
AIRSTRIPS = {
    "solukhumbu": ("Lukla", "kathmandu"),
    "mustang":    ("Jomsom", "pokhara"),
    "dolpa":      ("Juphal", "nepalgunj"),
    "humla":      ("Simikot", "nepalgunj"),
    "mugu":       ("Talcha", "nepalgunj"),
    "taplejung":  ("Suketar", "biratnagar"),
}


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _half(x):
    return max(0.5, round(x * 2) / 2)


def _has_coords(p):
    return p.get("lat") is not None and p.get("lon") is not None


def _dist(a, b):
    if not (_has_coords(a) and _has_coords(b)):
        return None
    return haversine_km(a["lat"], a["lon"], b["lat"], b["lon"])


def nearest_hub(p, radius=HUB_RADIUS_KM):
    """Hub key for a point within `radius` km of a hub (or the hub itself)."""
    if p.get("key") in HUBS:
        return p["key"]
    if not _has_coords(p):
        return None
    best, best_d = None, radius
    for key, hub in HUBS.items():
        d = _dist(p, hub)
        if d is not None and d <= best_d:
            best, best_d = key, d
    return best


def _curated(ha, hb):
    if not ha or not hb or ha == hb:
        return None
    return CURATED.get((ha, hb)) or CURATED.get((hb, ha))


def _connect(p, hub):
    """Hours from point p to a hub, and whether that hop is by air."""
    d = _dist(p, HUBS[hub])
    if d is not None and d <= HUB_RADIUS_KM:
        return 0, False
    cur = _curated(nearest_hub(p), hub)
    if cur:
        bus, flight = cur
        return (flight + 1, True) if flight else (bus, False)
    if d is None:
        return DEFAULT_HOURS, False
    return _half(d * ROAD_FACTOR / AVG_SPEED_KMH), False


def leg(a, b):
    """Transfer from a to b: mode, hours (door to door), km, note, alternative."""
    out = {"from": a.get("name"), "to": b.get("name"), "mode": "bus / jeep",
           "hours": DEFAULT_HOURS, "km": None, "note": "",
           "alt_mode": None, "alt_hours": None}

    # Fly-in destinations: a mountain flight to/from the airstrip, connecting
    # through the strip's hub (by air where a scheduled route exists).
    strip_b = AIRSTRIPS.get(b.get("district")) if b.get("access_type") == "Fly-in" else None
    strip_a = AIRSTRIPS.get(a.get("district")) if a.get("access_type") == "Fly-in" else None
    if strip_b or strip_a:
        inbound = bool(strip_b)
        name, hub = strip_b or strip_a
        other = a if inbound else b
        conn, by_air = _connect(other, hub)
        hub_name = HUBS[hub]["name"]
        out.update(mode=f"flight {'to' if inbound else 'from'} {name}", hours=3 + conn,
                   note=f"Mountain flight between {hub_name} and {name}; morning departures, "
                        "often delayed by weather.",
                   alt_mode=None, alt_hours=None)
        if conn:
            out["note"] += f" Connect through {hub_name} by {'air' if by_air else 'road'}."
        d = _dist(a, b)
        out["km"] = round(d) if d else None
        return out

    ha, hb = nearest_hub(a), nearest_hub(b)
    cur = _curated(ha, hb)
    d = _dist(a, b)

    if cur:
        bus, flight = cur
        extra = sum(_half(_dist(p, HUBS[h]) * ROAD_FACTOR / AVG_SPEED_KMH)
                    for p, h in ((a, ha), (b, hb))
                    if _dist(p, HUBS[h]) and _dist(p, HUBS[h]) > 5)
        out.update(mode="tourist bus", hours=bus + extra,
                   km=round(d * ROAD_FACTOR) if d else None,
                   note="Tourist buses leave around 7:00 from the main bus park.")
        if flight:
            out.update(alt_mode="flight", alt_hours=flight + extra)
    elif d is None:
        out["note"] = "Exact location unverified; ask locally for the best jeep or bus."
    else:
        km = d * ROAD_FACTOR
        out["km"] = round(km)
        out["hours"] = _half(km / AVG_SPEED_KMH)
        out["mode"] = "taxi" if km < 40 else ("tourist bus" if ha and hb else "bus / jeep")
        if km > 400 and HUBS.get(ha or "", {}).get("airport") and HUBS.get(hb or "", {}).get("airport"):
            out.update(alt_mode="flight", alt_hours=1)

    access = b.get("access_type")
    if access == "Trek":
        out["note"] = (out["note"] + " Road ends at the trailhead; the rest is on foot.").strip()
    elif access == "Road+Hike":
        out["hours"] += 1
        out["note"] = (out["note"] + " Includes a short hike from the road head.").strip()
    return out


def _loop_cost(start, order):
    pts = [start] + order + [start]
    total = 0.0
    for x, y in zip(pts, pts[1:]):
        d = _dist(x, y)
        total += d if d is not None else DEFAULT_HOURS * AVG_SPEED_KMH / ROAD_FACTOR
    return total


def order_route(start, stops):
    """Order stops into a short closed loop from `start` (nearest neighbour,
    then 2-opt). Returns the stops only, in visiting order."""
    remaining = list(stops)
    order, cur = [], start
    while remaining:
        nxt = min(remaining, key=lambda p: _dist(cur, p) if _dist(cur, p) is not None else 1e9)
        order.append(nxt)
        remaining.remove(nxt)
        cur = nxt

    improved = True
    while improved and len(order) > 2:
        improved = False
        best = _loop_cost(start, order)
        for i in range(len(order) - 1):
            for j in range(i + 1, len(order)):
                cand = order[:i] + order[i:j + 1][::-1] + order[j + 1:]
                c = _loop_cost(start, cand)
                if c < best - 1e-6:
                    order, best, improved = cand, c, True
    return order
