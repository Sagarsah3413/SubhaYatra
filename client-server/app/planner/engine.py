"""Plan builder: turns a trip request into a day-by-day Nepal itinerary.

Steps: resolve places (or pick them from interests), order them into a loop
from the start hub, size the stay at each stop, fit to the requested number of
days (trim or extend), then lay out days with transfer legs, acclimatisation
and weather-buffer days, permits, warnings and NPR costs.
"""

import re

from . import data, routing, rules

MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PACE = {"relaxed": 1.5, "balanced": 1.0, "packed": 0.75}
LONG_LEG_HOURS = 6      # a transfer longer than this takes the whole day
MAX_DAYS = 45
MAX_PLACES = 15         # routing is cubic in stops; keeps the public endpoint cheap
MAX_IDS = 200           # raw list cap, before dedupe and lookup
SKIP_NAME_WORDS = ("lesser", "tiny", "spots", "small shrine")

FALLBACK_ACTIVITIES = {
    "Cultural & Religious Sites": ["Visit the main temple and courtyards", "Walk the old town lanes",
                                   "Try local Newari or Thakali food"],
    "Natural Attractions": ["Sunrise viewpoint hike", "Lakeside or riverside walk", "Photography walk"],
    "Village & Rural Tourism": ["Homestay with a local family", "Village and farm walk", "Local cooking session"],
    "Wildlife & Conservation": ["Jeep or canoe safari", "Guided jungle walk", "Evening Tharu cultural dance"],
    "Trekking & Adventure": ["Trek to the next village (5-6 h)", "Viewpoint side hike", "Rest and rehydrate"],
    "Urban & Modern Attractions": ["City walk and markets", "Museum visit", "Evening food street"],
    "Wellness & Relaxation": ["Yoga or meditation session", "Spa or hot spring", "Slow walk and reading"],
}
GENERIC_STAY = {
    "mountain": {"budget": "Tea house lodge", "mid": "Lodge with attached bathroom", "luxury": "Premium mountain lodge"},
    "city":     {"budget": "Guesthouse", "mid": "Mid-range hotel", "luxury": "Boutique heritage hotel"},
    "rural":    {"budget": "Homestay", "mid": "Resort / lodge", "luxury": "Luxury resort"},
}
PRICE_ORDER = {"low": 0, "budget": 0, "medium": 1, "mid": 1, "moderate": 1, "high": 2, "luxury": 2}


# ── Request handling ──────────────────────────────────────────────────────

def _int(value, lo, hi, default=None):
    if value is None or value == "":
        return default
    if isinstance(value, bool) or (isinstance(value, float) and not value.is_integer()):
        raise ValueError(f"Expected a whole number, got {value!r}")
    try:
        v = int(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"Expected a whole number, got {value!r}")
    if not lo <= v <= hi:
        raise ValueError(f"Value {v} must be between {lo} and {hi}")
    return v


def _choice(value, allowed, default):
    """A known option string, the default when absent, else a 400."""
    if value is None or value == "":
        return default
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"Unknown option {value!r}; expected one of {', '.join(allowed)}")
    return value


def _parse(req):
    if not isinstance(req, dict):
        raise ValueError("Send the trip details as a JSON object.")
    days = _int(req.get("days"), 1, MAX_DAYS, 7)
    month = _int(req.get("month"), 1, 12, None)
    start = _choice(req.get("start"), tuple(data.HUBS), "kathmandu")
    pace = _choice(req.get("pace"), tuple(PACE), "balanced")
    tier = _choice(req.get("tier"), rules.TIERS, "mid")
    group = _choice(req.get("group"), rules.GROUPS, "foreign")
    travellers = _int(req.get("travellers"), 1, 20, 1)
    ids = req.get("place_ids") or []
    interests = req.get("interests") or []
    if not isinstance(ids, list) or not isinstance(interests, list):
        raise ValueError("place_ids and interests must be lists")
    if len(ids) > MAX_IDS or len(interests) > 20:
        raise ValueError(f"Choose at most {MAX_PLACES} places.")
    return {"days": days, "month": month, "start": start, "pace": pace, "tier": tier,
            "group": group, "travellers": travellers, "place_ids": ids,
            "interests": [str(i) for i in interests]}


def _resolve(ids, warnings):
    seen, places, missing = set(), [], []
    for raw in ids:
        p = data.get_place(raw)
        if p is None:
            missing.append(str(raw)[:20])
        elif p["id"] not in seen:
            seen.add(p["id"])
            places.append(p)
    if missing:
        shown = ", ".join(missing[:5]) + (" and more" if len(missing) > 5 else "")
        warnings.append(f"{len(missing)} place(s) were not found and were skipped: {shown}.")
    if len(places) > MAX_PLACES:
        raise ValueError(f"Choose at most {MAX_PLACES} places; you chose {len(places)}.")
    return places


def _pick_by_interest(inp, start):
    """Choose well-spaced, in-season, reachable places matching interests."""
    want = set(inp["interests"])
    trekking = "Trekking & Adventure" in want
    count = max(1, min(5, inp["days"] // 3))
    cands = []
    for p in data.all_places():
        name = p["name"].lower()
        if p["category"] not in want or p["lat"] is None:
            continue
        if any(w in name for w in SKIP_NAME_WORDS):
            continue
        if rules.in_season(p, inp["month"]) is False:
            continue
        if not trekking and (p["difficulty"] == "Hard" or p["access_type"] in ("Trek", "Fly-in")):
            continue
        cands.append(p)

    chosen, cur = [], start
    while cands and len(chosen) < count:
        def score(p):
            d = routing.haversine_km(cur["lat"], cur["lon"], p["lat"], p["lon"])
            return d - 40 * bool(p["hotels"]) - 10 * min(len(p["activities"]), 3)
        best = min(cands, key=score)
        chosen.append(best)
        cur = best
        cands = [c for c in cands if c is not best and all(
            routing.haversine_km(c["lat"], c["lon"], x["lat"], x["lon"]) >= 25 for x in chosen)]
    return chosen


# ── Sizing ────────────────────────────────────────────────────────────────

def _base_nights(p):
    name = p["name"].lower()
    if rules.is_high_altitude(p):
        return 8 if ("base camp" in name or "everest" in name) else 5
    if p["access_type"] == "Trek":
        return 4
    if p["access_type"] == "Fly-in":
        return 3
    if p["category"] == "Wildlife & Conservation" or "national park" in name:
        return 2
    if p["access_type"] == "Road+Hike" or p["category"] == "Natural Attractions":
        return 2
    return 1


def _min_nights(p):
    return 3 if rules.is_high_altitude(p) else 1


def _choose_mode(leg, tier):
    """Pick bus or flight by budget tier; returns the leg actually used."""
    if leg["alt_mode"] == "flight" and leg["alt_hours"] and (
            tier == "luxury" or (tier == "mid" and leg["hours"] >= 10)):
        alt = dict(leg, mode="flight", hours=leg["alt_hours"],
                   alt_mode=leg["mode"], alt_hours=leg["hours"],
                   note="Domestic flight; arrive at the airport 1 h early.")
        return alt
    return leg


def _layout(start, route, nights, tier):
    legs = [_choose_mode(routing.leg(a, b), tier) for a, b in zip([start] + route, route)]
    ret = _choose_mode(routing.leg(route[-1], start), tier) if route else None
    high = next((i for i, p in enumerate(route) if rules.is_high_altitude(p)), None)
    flyin = {i for i, l in enumerate(legs) if l["mode"].startswith("flight to")}
    total = sum(n + (1 if l["hours"] > LONG_LEG_HOURS else 0) for n, l in zip(nights, legs))
    total += (1 if high is not None else 0) + len(flyin) + 1  # + return day
    return legs, ret, high, flyin, total


def _fit(start, route, inp, warnings):
    """Trim or extend the stay so the plan fills exactly the requested days."""
    mult = PACE[inp["pace"]]
    nights = [max(_min_nights(p), round(_base_nights(p) * mult)) for p in route]

    while True:
        legs, ret, high, flyin, total = _layout(start, route, nights, inp["tier"])
        if total <= inp["days"]:
            break
        # 1) shorten the longest stay that can still shrink
        shrink = [i for i, p in enumerate(route) if nights[i] > _min_nights(p)]
        if shrink:
            i = max(shrink, key=lambda k: nights[k])
            nights[i] -= 1
            continue
        # 2) drop the stop furthest from the start
        if len(route) > 1:
            far = max(range(len(route)), key=lambda k: routing._dist(start, route[k]) or 0)
            warnings.append(f"Dropped {route[far]['name']}: not enough days to include it.")
            route = route[:far] + route[far + 1:]
            nights = nights[:far] + nights[far + 1:]
            route_order = routing.order_route(start, route)
            nights = [nights[route.index(p)] for p in route_order]
            route = route_order
            continue
        raise ValueError(f"{route[0]['name']} needs at least {total} days "
                         f"(including travel back to {start['name']}). Add days or choose a closer place.")

    # Extend: hand out spare days, longest natural stays first.
    spare = inp["days"] - total
    order = sorted(range(len(route)), key=lambda k: -_base_nights(route[k]))
    k = 0
    while spare > 0 and order:
        nights[order[k % len(order)]] += 1
        spare -= 1
        k += 1
    return route, nights


# ── Day layout ────────────────────────────────────────────────────────────

def _activities(p):
    acts = list(dict.fromkeys(p["activities"]))
    for a in FALLBACK_ACTIVITIES.get(p["category"], FALLBACK_ACTIVITIES["Natural Attractions"]):
        if a not in acts:
            acts.append(a)
    return acts


def _stay(p, tier):
    hotels = p["hotels"]
    if hotels:
        ranked = sorted(hotels, key=lambda h: PRICE_ORDER.get((h["price"] or "medium").split()[0].lower(), 1))
        idx = {"budget": 0, "mid": len(ranked) // 2, "luxury": len(ranked) - 1}[tier]
        return ranked[idx]
    return {"name": GENERIC_STAY[rules.zone(p)][tier], "price": None}


def _eat(p, n):
    rs = p["restaurants"]
    return rs[n % len(rs)] if rs else None


def _cap(text):
    """Uppercase the first letter only (str.capitalize lowercases the rest)."""
    return text[:1].upper() + text[1:]


def _brief(p):
    return {"id": p.get("id"), "name": p["name"], "district": p.get("district", ""),
            "category": p.get("category", ""), "lat": p.get("lat"), "lon": p.get("lon")}


def build_plan(req):
    inp = _parse(req or {})
    warnings, tips = [], []
    start = data.HUBS[inp["start"]]

    places = _resolve(inp["place_ids"], warnings)
    if not places and inp["interests"]:
        places = _pick_by_interest(inp, start)
    if not places:
        raise ValueError("Pick at least one place or interest to plan a trip.")

    route = routing.order_route(start, places)
    route, nights = _fit(start, route, inp, warnings)
    legs, ret, high, flyin, _ = _layout(start, route, nights, inp["tier"])
    tier, group = inp["tier"], inp["group"]

    days = []

    def add(place, kind, title, acts, transfer=None, stay=True):
        dc = rules.daily_cost(place, tier, group)
        if kind in ("transfer", "return"):
            dc["local"] = 0
        if not stay:
            dc["stay"] = 0
        tcost = rules.leg_cost(transfer, tier, group) if transfer else 0
        days.append({
            "day": len(days) + 1, "place": _brief(place), "kind": kind, "title": title,
            "transfer": routing.public(transfer), "activities": acts,
            "stay": _stay(place, tier) if stay else None,
            "eat": _eat(place, len(days)),
            "cost": dc["stay"] + dc["food"] + dc["local"] + tcost,
            "cost_parts": {**dc, "transport": tcost},
        })

    for i, p in enumerate(route):
        leg, acts = legs[i], _activities(p)
        long_leg = leg["hours"] > LONG_LEG_HOURS
        trek = rules.zone(p) == "mountain" or p["access_type"] == "Trek"
        if long_leg:
            add(p, "transfer", f"Travel to {p['name']}", [
                f"{_cap(leg['mode'])} from {leg['from']} (~{leg['hours']:g} h)",
                "Check in, rest and an easy evening walk"], transfer=leg)
        for k in range(nights[i]):
            if k == 0 and not long_leg:
                add(p, "arrival", f"Arrive in {p['name']}", [
                    f"{_cap(leg['mode'])} from {leg['from']} (~{leg['hours']:g} h)",
                    acts[0]], transfer=leg)
            else:
                a = acts[(2 * k) % len(acts)]
                b = acts[(2 * k + 1) % len(acts)]
                label = f"Trek day {k + 1}" if trek else f"Explore {p['name']}"
                add(p, "explore", f"{label}", [a, b] if a != b else [a])
            if i == high and k == 0:
                add(p, "acclimatise", f"Acclimatisation day at {p['name']}", [
                    "Short hike 300-500 m higher, then return to sleep lower",
                    "Drink 3-4 litres of water; avoid alcohol"])
        if i in flyin:
            add(p, "buffer", "Spare day for flight delays", [
                "Mountain flights are often cancelled by cloud or wind",
                f"If flights run on time, use this day around {p['name']} or back in the city"])

    add(start, "return", f"Return to {start['name']}", [
        f"{_cap(ret['mode'])} from {ret['from']} (~{ret['hours']:g} h)",
        "Souvenir shopping and a farewell dinner"], transfer=ret, stay=False)
    assert len(days) == inp["days"], (len(days), inp["days"])

    # Warnings
    month = inp["month"]
    for p in route:
        if rules.in_season(p, month) is False:
            best = ", ".join(MONTHS[m] for m in p["season_months"])
            warnings.append(f"{p['name']} is outside its best season in {MONTHS[month]} (best: {best}).")
    if month in (6, 7, 8) and any(p["access_type"] in ("Trek", "Road+Hike", "Fly-in") for p in route):
        warnings.append("June-August is monsoon: expect landslides on roads, leeches on trails "
                        "and cancelled mountain flights.")
    if month in (12, 1, 2) and high is not None:
        warnings.append("Dec-Feb is very cold at altitude and high passes may be closed by snow.")

    # Tips
    tips.append("Carry cash in NPR: ATMs are scarce outside cities and trekking regions.")
    tips.append("Buy a local SIM (Ncell or NTC) with your passport for maps and calls.")
    if any("bus" in (l["mode"] or "") for l in legs + [ret]):
        tips.append("Tourist buses leave around 7:00; book a day ahead in Thamel or Lakeside.")
    if high is not None:
        tips.append("Above 3,000 m climb no more than 500 m per night; descend at the first sign of altitude sickness.")
    if flyin:
        tips.append("Book the first morning flight: afternoon winds often cancel mountain flights.")
    if month in (9, 10, 11):
        tips.append("Dashain and Tihar (Oct-Nov) fill buses and flights: book transport early.")
    permits = rules.permits_for(route, group)
    if permits and group != "nepali" and any(p["code"] in rules.TIMS_REGIONS for p in permits):
        tips.append("Foreign trekkers in most national parks need a licensed guide (rule since 2023).")

    cost = {k: sum(d["cost_parts"][k] for d in days) for k in ("stay", "food", "local", "transport")}
    permit_total = sum(p["fee_npr"] for p in permits)
    per_person = sum(cost.values()) + permit_total
    route_out = [dict(_brief(p), nights=n, access=p["access_type"]) for p, n in zip(route, nights)]
    short = [re.sub(r"\s*\(.*?\)", "", p["name"]).strip() for p in route]
    names = short[0] if len(short) == 1 else ", ".join(short[:-1]) + " and " + short[-1]
    return {
        "title": f"{inp['days']} days: {names}",
        "summary": (f"{len(route)} stop{'s' if len(route) != 1 else ''} from {start['name']}, "
                    f"{inp['pace']} pace, {tier} budget"
                    + (f", travelling in {MONTHS[month]}" if month else "") + "."),
        "start": _brief(start),
        "days": inp["days"],
        "month": month,
        "route": route_out,
        "dailyPlan": days,
        "permits": permits,
        "warnings": warnings,
        "tips": tips,
        "costs": {**cost, "permits": permit_total, "per_person": per_person,
                  "total": per_person * inp["travellers"], "currency": "NPR"},
        "inputs": inp,
    }
