"""Routing: transfer legs between two points and geographic stop ordering.

Legs between hubs, trailheads and hill towns come from the dated reference
tables (app/planner/reference.py): typical hours as a range, vehicle and
fare. Everything else is estimated from straight-line distance times a
winding-road factor, at 20 km/h in the hills and 40 km/h in the Terai.
"""

import math

from . import reference as ref
from .data import HUBS

ROAD_FACTOR = 1.5        # mountain roads are far longer than the straight line
AVG_SPEED_KMH = 30       # loop-cost heuristic only
HILL_SPEED_KMH = 20      # winding hill roads, incl. stops
TERAI_SPEED_KMH = 40     # flat Terai highways, incl. stops
HILL_MIN_LAT = 27.8      # south of this, outside hill districts, counts as Terai
TRAILHEAD_RADIUS_KM = 10
AIRPORT_TIME_H = 1       # check-in and transfer added to a flight's air time
# Months when Lukla flights leave from Manthali (Ramechhap), not Kathmandu.
LUKLA_MANTHALI_MONTHS = {3, 4, 5, 9, 10, 11}
HUB_RADIUS_KM = 25       # a place this close to a hub is treated as that hub
DEFAULT_HOURS = 6        # leg with unknown coordinates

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


def _flight_hours(minutes):
    return _half(minutes / 60.0)


def _curated(ha, hb):
    """(road hours midpoint, flight hours or None) between two hubs, from the reference tables."""
    if not ha or not hb or ha == hb:
        return None
    key = frozenset({ha, hb})
    road, fl = ref.ROAD.get(key), ref.FLIGHTS.get(key)
    if not road:
        return None
    return sum(road["hours"]) / 2, (_flight_hours(fl["minutes"]) if fl else None)


def _point(key):
    if key in HUBS:
        return HUBS[key]
    th = ref.TRAILHEADS[key]
    return {"key": key, "name": th["name"], "lat": th["lat"], "lon": th["lon"]}


def ref_key(p):
    """Reference key for a point: its hub, or a trailhead within 10 km."""
    hub = nearest_hub(p)
    if hub:
        return hub
    if p.get("key") in ref.TRAILHEADS:
        return p["key"]
    if not _has_coords(p):
        return None
    best, best_d = None, TRAILHEAD_RADIUS_KM
    for key, th in ref.TRAILHEADS.items():
        d = haversine_km(p["lat"], p["lon"], th["lat"], th["lon"])
        if d <= best_d:
            best, best_d = key, d
    return best


def _base(a_key, b_key):
    a, b = _point(a_key), _point(b_key)
    d = _dist(a, b)
    return {"from": a["name"], "to": b["name"], "mode": "bus / jeep", "hours": DEFAULT_HOURS,
            "hours_range": (DEFAULT_HOURS, DEFAULT_HOURS), "km": round(d * ROAD_FACTOR) if d else None,
            "note": "", "alt_mode": None, "alt_hours": None, "route_key": frozenset({a_key, b_key}),
            "monsoon_risk": False, "legs": []}


def _single(a_key, b_key):
    """One reference segment between two keys (road preferred, flight as alternative)."""
    key = frozenset({a_key, b_key})
    out = _base(a_key, b_key)
    road, fl = ref.ROAD.get(key), ref.FLIGHTS.get(key)
    if road:
        lo, hi = road["hours"]
        out.update(mode=road["vehicle"], hours=_half((lo + hi) / 2), hours_range=(lo, hi),
                   monsoon_risk=road["monsoon_risk"])
        if fl:
            out.update(alt_mode="flight", alt_hours=_flight_hours(fl["minutes"]))
    elif fl:
        h = _flight_hours(fl["minutes"]) + AIRPORT_TIME_H
        out.update(mode="flight", hours=h, hours_range=(h, h),
                   note="Domestic flight; arrive at the airport 1 h early. Mountain flights are often delayed by weather.")
        out["km"] = round(out["km"] / ROAD_FACTOR) if out["km"] else None
    else:
        return None
    return out


def segment(a_key, b_key, month=None):
    """Transfer between two reference points (hub or trailhead keys).

    Kathmandu-Lukla in peak months (or with no month) goes by road to Manthali
    and flies from there; the result then carries both parts in `legs`."""
    if {a_key, b_key} == {"kathmandu", "lukla"} and (month is None or month in LUKLA_MANTHALI_MONTHS):
        outbound = a_key == "kathmandu"
        parts = ([_single("kathmandu", "manthali"), _single("manthali", "lukla")] if outbound
                 else [_single("lukla", "manthali"), _single("manthali", "kathmandu")])
        out = _base(a_key, b_key)
        out.update(mode="jeep + flight via Manthali", hours=sum(p["hours"] for p in parts),
                   hours_range=(sum(p["hours_range"][0] for p in parts), sum(p["hours_range"][1] for p in parts)),
                   monsoon_risk=any(p["monsoon_risk"] for p in parts), legs=parts, route_key=None)
        when = "In peak months (Mar-May, Sep-Nov)" if month else "Kathmandu or Manthali depending on season: in peak months (Mar-May, Sep-Nov)"
        out["note"] = (f"{when} Lukla flights leave from Manthali (Ramechhap), 4-5 h by road from Kathmandu; "
                       "jeeps leave around 02:00 for the morning flights. Flights are often delayed by weather.")
        if not month:
            out["note"] = out["note"].replace("Kathmandu or Manthali depending on season: in", "Kathmandu or Manthali depending on season. In")
        return out
    one = _single(a_key, b_key)
    if one is None:
        raise KeyError(f"No reference segment between {a_key} and {b_key}")
    one["legs"] = [dict(one, legs=[])]
    return one


def public(leg):
    """A leg safe to serialise as JSON: drops internal route keys, keeps everything else."""
    if not leg:
        return leg
    out = {k: v for k, v in leg.items() if k != "route_key"}
    if "hours_range" in out:
        out["hours_range"] = list(out["hours_range"])
    out["legs"] = [public(x) for x in leg.get("legs") or []]
    return out


def _terai(p):
    from .pricing import TERAI_DISTRICTS
    district = (p.get("district") or "").lower()
    if district:
        return district in TERAI_DISTRICTS
    return p.get("lat") is not None and p["lat"] < HILL_MIN_LAT


def _road_speed(a, b):
    return TERAI_SPEED_KMH if _terai(a) and _terai(b) else HILL_SPEED_KMH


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
    return _half(d * ROAD_FACTOR / _road_speed(p, HUBS[hub])), False


def leg(a, b, month=None):
    """Transfer from a to b: mode, hours (door to door), km, note, alternative.

    Also: route_key (reference key for fares, or None), hours_range,
    monsoon_risk, and legs (sub-legs for a multi-part journey)."""
    out = {"from": a.get("name"), "to": b.get("name"), "mode": "bus / jeep",
           "hours": DEFAULT_HOURS, "hours_range": (DEFAULT_HOURS, DEFAULT_HOURS), "km": None, "note": "",
           "alt_mode": None, "alt_hours": None, "route_key": None, "monsoon_risk": False, "legs": []}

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
        strip_key = name.lower()
        if frozenset({strip_key, hub}) in ref.FLIGHTS:
            out["route_key"] = frozenset({strip_key, hub})
        out.update(mode=f"flight {'to' if inbound else 'from'} {name}", hours=3 + conn, hours_range=(3 + conn, 3 + conn),
                   note=f"Mountain flight between {hub_name} and {name}; morning departures, "
                        "often delayed by weather.",
                   alt_mode=None, alt_hours=None)
        # The mountain flight itself; Lukla from Kathmandu follows the Manthali season rule.
        if strip_key == "lukla" and hub == "kathmandu":
            hop = segment(hub, strip_key, month) if inbound else segment(strip_key, hub, month)
        else:
            hop = None
        if hop and len(hop["legs"]) > 1:
            out.update(mode=f"{out['mode']} via Manthali", hours=hop["hours"] + conn,
                       hours_range=(hop["hours_range"][0] + conn, hop["hours_range"][1] + conn),
                       note=hop["note"], route_key=None)
        flight_parts = hop["legs"] if hop else [dict(out, legs=[])]
        if conn:
            out["note"] += f" Connect through {hub_name} by {'air' if by_air else 'road'}."
            link = _hub_link(other, hub, by_air, inbound)
            parts = [link] + flight_parts if inbound else flight_parts + [link]
        else:
            parts = flight_parts
        out["legs"] = [dict(p, legs=[]) for p in parts]
        out["monsoon_risk"] = any(p.get("monsoon_risk") for p in parts)
        d = _dist(a, b)
        out["km"] = round(d) if d else None
        return out

    ha, hb = nearest_hub(a), nearest_hub(b)
    ka, kb = ref_key(a), ref_key(b)
    d = _dist(a, b)
    if ka and kb and ka != kb and (ha is None or hb is None):
        try:
            seg = segment(ka, kb, month)
        except KeyError:
            seg = None
        if seg:
            out.update({k: v for k, v in seg.items() if k not in ("from", "to")})
            return _access(out, b)
    cur = _curated(ha, hb)

    if cur:
        bus, flight = cur
        extra = sum(_half(_dist(p, HUBS[h]) * ROAD_FACTOR / _road_speed(p, HUBS[h]))
                    for p, h in ((a, ha), (b, hb))
                    if _dist(p, HUBS[h]) and _dist(p, HUBS[h]) > 5)
        road = ref.ROAD[frozenset({ha, hb})]
        out.update(mode=road["vehicle"], hours=_half(bus + extra),
                   hours_range=(road["hours"][0] + extra, road["hours"][1] + extra),
                   km=round(d * ROAD_FACTOR) if d else None, route_key=frozenset({ha, hb}),
                   monsoon_risk=road["monsoon_risk"],
                   note="Tourist buses leave around 7:00 from the main bus park.")
        if flight:
            out.update(alt_mode="flight", alt_hours=flight + extra)
    elif d is None:
        out["note"] = "Exact location unverified; ask locally for the best jeep or bus."
    else:
        km = d * ROAD_FACTOR
        out["km"] = round(km)
        out["hours"] = _half(km / _road_speed(a, b))
        out["hours_range"] = (out["hours"], _half(out["hours"] * 1.3))
        out["mode"] = "taxi" if km < 40 else ("tourist bus" if ha and hb else "bus / jeep")
        if km > 400 and HUBS.get(ha or "", {}).get("airport") and HUBS.get(hb or "", {}).get("airport"):
            out.update(alt_mode="flight", alt_hours=1)

    return _access(out, b)


def _hub_link(other, hub, by_air, inbound):
    """The connection between a place and a fly-in strip's hub, as one priced part."""
    oh = nearest_hub(other)
    a_key, b_key = (oh, hub) if inbound else (hub, oh)
    key = frozenset({oh, hub}) if oh else None
    name = other.get("name")
    names = (name, HUBS[hub]["name"]) if inbound else (HUBS[hub]["name"], name)
    part = {"from": names[0], "to": names[1], "mode": "bus / jeep", "hours": DEFAULT_HOURS,
            "hours_range": (DEFAULT_HOURS, DEFAULT_HOURS), "km": None, "note": "",
            "alt_mode": None, "alt_hours": None, "route_key": None, "monsoon_risk": False}
    if key and by_air and key in ref.FLIGHTS:
        h = _flight_hours(ref.FLIGHTS[key]["minutes"]) + AIRPORT_TIME_H
        part.update(mode="flight", hours=h, hours_range=(h, h), route_key=key)
    elif key and key in ref.ROAD:
        seg = _single(a_key, b_key)
        part.update({k: v for k, v in seg.items() if k not in ("from", "to", "legs")})
    else:
        d = _dist(other, HUBS[hub])
        if d is not None:
            km = d * ROAD_FACTOR
            part.update(km=round(km), hours=_half(km / _road_speed(other, HUBS[hub])))
            part["hours_range"] = (part["hours"], _half(part["hours"] * 1.3))
    return part


def _access(out, b):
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
