"""Plan builder: turns a trip request into a day-by-day Nepal itinerary.

Steps: resolve places (or pick them from interests), fold places that belong
to a classic trek into one trek block per trek, order stops and blocks into a
loop from the start hub, size the stay at each stop, fit to the requested
number of days (trim or extend), then lay out days: transfer legs, trek stages
with their sleeping altitudes, acclimatisation and flight-spare days, permits,
warnings, and per-person NPR cost ranges with their sources.

Every amount is a (lo, hi) range from `reference.py` (see `pricing.py`). The
older numeric fields (`cost`, `cost_parts`, `costs.stay` ...) are kept as
midpoints rounded to NPR 500 so saved plans and older clients still work.
"""

import re

from . import data, pricing, routing, rules, treks
from . import reference as ref

MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PACE = {"relaxed": 1.5, "balanced": 1.0, "packed": 0.75}
LONG_LEG_HOURS = 6      # a transfer longer than this takes the whole day
MERGE_HOURS = 9         # a short road access and a trek stage fit in one day up to this
MAX_DAYS = 45
MAX_PLACES = 15         # routing is cubic in stops; keeps the public endpoint cheap
MAX_IDS = 200           # raw list cap, before dedupe and lookup
MAX_TREKS = 3
MONSOON_MONTHS = (6, 7, 8, 9)
LUXURY_TREK_REGIONS = ("Khumbu", "Annapurna")   # trails with real comfort lodges
LUXURY_MAX_ALT = 4000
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
EXCLUDES = ["International flights", "Travel insurance (on treks, one that covers helicopter rescue)",
            "Tips for guides, porters and drivers", "Trekking gear", "Nepal visa fee"]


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


def _flag(value, name):
    if value is None:
        return None
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be true or false")
    return value


def _trek_ids(value):
    value = value or []
    if not isinstance(value, list):
        raise ValueError("treks must be a list")
    if len(value) > MAX_TREKS:
        raise ValueError(f"Choose at most {MAX_TREKS} treks.")
    for t in value:
        if not isinstance(t, str) or t not in treks.TREKS:
            raise ValueError(f"Unknown trek {str(t)[:30]!r}; expected one of {', '.join(treks.TREKS)}")
    return list(dict.fromkeys(value))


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
            "interests": [str(i) for i in interests], "treks": _trek_ids(req.get("treks")),
            "guide": _flag(req.get("guide"), "guide"), "porter": bool(_flag(req.get("porter"), "porter"))}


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
    """Choose well-spaced, in-season, reachable places matching interests.
    Places on a classic trek are left out: a trek is chosen on purpose."""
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
        if treks.match([p]):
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


# ── Trek blocks ───────────────────────────────────────────────────────────

def _ref_point(key):
    return dict(routing._point(key), key=key)


def _block(tid, places):
    """A trek as one routable stop, sitting at the point the trek is entered from."""
    t = treks.TREKS[tid]
    anchor = _ref_point(t["access_in"][0])
    main = places[0] if places else None
    loc = main if main and main.get("lat") is not None else _ref_point(t["access_in"][1])
    return {
        "trek": tid, "id": main["id"] if main else None, "name": t["name"],
        "lat": anchor["lat"], "lon": anchor["lon"], "anchor": anchor,
        "exit": _ref_point(t["access_out"][1]), "places": places,
        "loc": {"lat": loc["lat"], "lon": loc["lon"]},
        "district": (main or {}).get("district", ""), "category": "Trekking & Adventure",
        "access_type": "Trek", "season_months": sorted(t["best_months"]),
    }


def _entry(item):
    return item["anchor"] if item.get("trek") else item


def _exit(item):
    return item["exit"] if item.get("trek") else item


def _same(a, b):
    return bool(a.get("key")) and a.get("key") == b.get("key")


def _parts(t):
    return (t.get("legs") or [t]) if t else []


def _flies(t):
    return any("flight" in (p.get("mode") or "").lower() for p in _parts(t))


def _chain(legs):
    """Several transfers taken back to back, as one transfer with sub-legs."""
    legs = [x for x in legs if x]
    if len(legs) == 1:
        return legs[0]
    kms = [x.get("km") for x in legs]
    return {"from": legs[0]["from"], "to": legs[-1]["to"],
            "mode": ", then ".join(x["mode"] for x in legs),
            "hours": sum(x["hours"] for x in legs),
            "hours_range": (sum(x["hours_range"][0] for x in legs), sum(x["hours_range"][1] for x in legs)),
            "km": sum(kms) if all(k is not None for k in kms) else None,
            "note": " ".join(x["note"] for x in legs if x.get("note")),
            "alt_mode": None, "alt_hours": None, "route_key": None,
            "monsoon_risk": any(x.get("monsoon_risk") for x in legs),
            "legs": [p for x in legs for p in _parts(x)]}


def _stages(tid, extra_acc):
    """The trek's stages, with one more rest day for a relaxed pace if asked."""
    stages = list(treks.TREKS[tid]["stages"])
    if extra_acc:
        acc = [i for i, s in enumerate(stages) if s["kind"] == "acclimatise"]
        pool = acc or range(len(stages))
        i = max(pool, key=lambda k: stages[k]["alt"])
        s = stages[i]
        stages.insert(i + 1, {"village": s["village"], "alt": s["alt"], "hours": 3, "kind": "acclimatise",
                              "note": "Extra rest day for a relaxed pace: short hike higher, sleep low."})
    return stages


# ── Day layout ────────────────────────────────────────────────────────────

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
        h = leg["alt_hours"]
        return dict(leg, mode="flight", hours=h, hours_range=(h, h),
                    alt_mode=leg["mode"], alt_hours=leg["hours"], legs=[],
                    note="Domestic flight; arrive at the airport 1 h early.")
    return leg


def _activities(p):
    acts = list(dict.fromkeys(p["activities"]))
    for a in FALLBACK_ACTIVITIES.get(p["category"], FALLBACK_ACTIVITIES["Natural Attractions"]):
        if a not in acts:
            acts.append(a)
    return acts


def _cap(text):
    """Uppercase the first letter only (str.capitalize lowercases the rest)."""
    return text[:1].upper() + text[1:]


def _go(t):
    return f"{_cap(t['mode'])} from {t['from']} to {t['to']} (~{t['hours']:g} h)"


def _trek_layout(day, prev, blk, extra_acc, inp, last, start):
    """Days for one trek block; returns the point the trek ends at."""
    tid, month, tier = blk["trek"], inp["month"], inp["tier"]
    t = treks.TREKS[tid]
    anchor, exit_pt = blk["anchor"], blk["exit"]

    def spot(village, alt):
        return {"id": blk["id"], "name": village, "district": blk["district"],
                "category": "Trekking & Adventure", "access_type": "Trek",
                "lat": blk["loc"]["lat"], "lon": blk["loc"]["lon"], "alt": alt}

    def info(stage, alt, hours, kind):
        return {"id": tid, "name": t["name"], "stage": stage, "alt": alt, "hours": hours, "kind": kind}

    pre = None if _same(prev, anchor) else _choose_mode(routing.leg(prev, anchor, month), tier)
    if pre and pre["hours"] > LONG_LEG_HOURS:
        day(anchor, "transfer", f"Travel to {anchor['name']}",
            [_go(pre), f"Rest and buy last supplies before the {t['name']} trek"], transfer=pre)
        pre = None
    into = _chain([pre, routing.segment(*t["access_in"], month)])
    out = _choose_mode(routing.segment(*t["access_out"], month), tier)
    stages = _stages(tid, extra_acc)
    merge_in = not _flies(into) and into["hours"] + stages[0]["hours"] <= MERGE_HOURS
    merge_out = not _flies(out) and stages[-1]["hours"] + out["hours"] <= MERGE_HOURS

    if not merge_in:
        th = _ref_point(t["access_in"][1])
        day(spot(th["name"], t["start_alt"]), "transfer", f"Travel to {th['name']}",
            [_go(into), "Check in and rest for tomorrow's walk"],
            transfer=into, alt=t["start_alt"], trek=info(None, t["start_alt"], into["hours"], "access"),
            guided=True)

    for n, s in enumerate(stages, 1):
        alt, kind = s["alt"], s["kind"]
        if kind == "acclimatise":
            title = f"Acclimatisation day at {s['village']}"
            acts = [f"Rest day at {s['village']} ({alt:,} m)", s.get("note"),
                    "Drink 3-4 litres of water; avoid alcohol"]
        else:
            title = f"Trek to {s['village']}"
            acts = [f"Walk to {s['village']} ({alt:,} m, about {s['hours']:g} h)", s.get("note")]
        transfer, place, sleep_alt = None, spot(s["village"], alt), alt
        if n == 1 and merge_in:
            transfer = into
            acts.insert(0, _go(into))
        if n == len(stages) and merge_out:
            transfer = _chain([transfer, out]) if transfer else out
            acts.append(_go(out))
            place, sleep_alt = exit_pt, None
        day(place, "acclimatise" if kind == "acclimatise" else "trek", title, [a for a in acts if a],
            transfer=transfer, alt=sleep_alt, trek=info(n, alt, s["hours"], kind), guided=True)

    if not merge_out:
        day(exit_pt, "transfer", f"Travel back to {exit_pt['name']}",
            [_go(out), "Hot shower and a good dinner"],
            transfer=out, trek=info(None, t["start_alt"], out["hours"], "exit"), guided=True)
    if _flies(out) and not (last and _same(exit_pt, start)):
        day(exit_pt, "buffer", "Spare day for flight delays", [
            "Mountain flights are often cancelled by cloud or wind",
            f"If the flight ran on time, use this day around {exit_pt['name']}"])
    return exit_pt


def _plan_days(start, route, nights, inp, extra_acc=None, extra_end=0):
    """Day specs (no costs yet). The count is the plan's length."""
    month, tier = inp["month"], inp["tier"]
    extra_acc = extra_acc or {}
    out = []

    def day(place, kind, title, acts, transfer=None, stay=True, alt=None, trek=None,
            local=False, guided=False):
        out.append({"place": place, "kind": kind, "title": title, "acts": acts, "transfer": transfer,
                    "stay": stay, "alt": alt, "trek": trek, "local": local, "guided": guided})

    high = next((i for i, p in enumerate(route) if not p.get("trek") and rules.is_high_altitude(p)), None)
    prev = start
    for i, p in enumerate(route):
        if p.get("trek"):
            prev = _trek_layout(day, prev, p, extra_acc.get(p["trek"], 0), inp, i == len(route) - 1, start)
            continue
        leg = _choose_mode(routing.leg(prev, p, month), tier)
        acts = _activities(p)
        long_leg = leg["hours"] > LONG_LEG_HOURS
        trekky = rules.zone(p) == "mountain" or p["access_type"] == "Trek"
        if long_leg:
            day(p, "transfer", f"Travel to {p['name']}", [
                f"{_cap(leg['mode'])} from {leg['from']} (~{leg['hours']:g} h)",
                "Check in, rest and an easy evening walk"], transfer=leg)
        for k in range(nights[i]):
            if k == 0 and not long_leg:
                day(p, "arrival", f"Arrive in {p['name']}", [
                    f"{_cap(leg['mode'])} from {leg['from']} (~{leg['hours']:g} h)",
                    acts[0]], transfer=leg, local=True)
            else:
                a = acts[(2 * k) % len(acts)]
                b = acts[(2 * k + 1) % len(acts)]
                label = f"Trek day {k + 1}" if trekky else f"Explore {p['name']}"
                day(p, "explore", label, [a, b] if a != b else [a], local=True)
            if i == high and k == 0:
                day(p, "acclimatise", f"Acclimatisation day at {p['name']}", [
                    "Short hike 300-500 m higher, then return to sleep lower",
                    "Drink 3-4 litres of water; avoid alcohol"])
        if leg["mode"].startswith("flight to"):
            day(p, "buffer", "Spare day for flight delays", [
                "Mountain flights are often cancelled by cloud or wind",
                f"If flights run on time, use this day around {p['name']} or back in the city"])
        prev = p

    for _ in range(extra_end):
        day(prev, "explore", f"Free day in {prev['name']}", [
            "Spare day: rest, or a short walk or museum nearby",
            "Useful if weather delayed any part of the trip"], local=True)

    if _same(prev, start):
        day(start, "return", f"Last day in {start['name']}", [
            "Spare morning: covers a delayed mountain flight",
            "Souvenir shopping and a farewell dinner"], stay=False)
    else:
        ret = _choose_mode(routing.leg(prev, start, month), tier)
        day(start, "return", f"Return to {start['name']}", [
            f"{_cap(ret['mode'])} from {ret['from']} (~{ret['hours']:g} h)",
            "Souvenir shopping and a farewell dinner"], transfer=ret, stay=False)
    return out


def _fit(start, route, inp, warnings):
    """Trim or extend so the plan fills exactly the requested days. Trek
    blocks keep their full length; only ordinary stops shrink or drop."""
    mult = PACE[inp["pace"]]
    nights = [0 if p.get("trek") else max(_min_nights(p), round(_base_nights(p) * mult)) for p in route]

    while True:
        total = len(_plan_days(start, route, nights, inp))
        if total <= inp["days"]:
            break
        shrink = [i for i, p in enumerate(route) if not p.get("trek") and nights[i] > _min_nights(p)]
        if shrink:
            i = max(shrink, key=lambda k: nights[k])
            nights[i] -= 1
            continue
        plain = [k for k, p in enumerate(route) if not p.get("trek")]
        if len(route) > 1 and plain:
            far = max(plain, key=lambda k: routing._dist(start, route[k]) or 0)
            warnings.append(f"Dropped {route[far]['name']}: not enough days to include it.")
            kept = {id(p): n for k, (p, n) in enumerate(zip(route, nights)) if k != far}
            route = routing.order_route(start, [p for k, p in enumerate(route) if k != far])
            nights = [kept[id(p)] for p in route]
            continue
        blocks = [p["name"] for p in route if p.get("trek")]
        if blocks:
            names = " and ".join(blocks)
            raise ValueError(f"{names} {'needs' if len(blocks) == 1 else 'need'} at least {total} days "
                             f"(including travel back to {start['name']}). Add days or choose a shorter trek.")
        raise ValueError(f"{route[0]['name']} needs at least {total} days "
                         f"(including travel back to {start['name']}). Add days or choose a closer place.")

    spare = inp["days"] - total
    extra_acc = {}
    if inp["pace"] == "relaxed":
        for p in route:
            if p.get("trek") and spare > 0:
                extra_acc[p["trek"]] = 1
                spare -= 1
    order = sorted((k for k, p in enumerate(route) if not p.get("trek")),
                   key=lambda k: -_base_nights(route[k]))
    k = 0
    while spare > 0 and order:
        nights[order[k % len(order)]] += 1
        spare -= 1
        k += 1
    return route, nights, extra_acc, spare


# ── Costs ─────────────────────────────────────────────────────────────────

def _stay_tier(spec, tier):
    """Comfort lodges exist only low on the Everest and Annapurna trails; elsewhere
    a luxury trip sleeps in the best ordinary teahouse."""
    trek, alt = spec["trek"], spec["alt"]
    if tier != "luxury" or not trek or alt is None:
        return tier
    region = treks.TREKS[trek["id"]]["region"]
    return tier if region in LUXURY_TREK_REGIONS and alt < LUXURY_MAX_ALT else "mid"


def _stay(spec, tier):
    p, alt = spec["place"], spec["alt"]
    tier = _stay_tier(spec, tier)
    if alt is not None:
        band = next(b for b in ref.TEAHOUSE if alt <= b["max_alt"])
        lux = tier == "luxury" and "luxury" in band["room"]
        return {"name": f"{'Luxury lodge' if lux else 'Teahouse'} in {p['name']}"}
    hotels = p.get("hotels") or []
    if hotels:
        idx = {"budget": 0, "mid": len(hotels) // 2, "luxury": len(hotels) - 1}[tier]
        return {"name": hotels[idx]["name"]}
    return {"name": GENERIC_STAY[rules.zone(p)][tier]}


def _eat(p, n):
    rs = p.get("restaurants") or []
    return {"name": rs[n % len(rs)]["name"]} if rs else None


def _fare_source(part):
    key = part.get("route_key")
    if not key:
        return None
    if "flight" in (part.get("mode") or "").lower() and key in ref.FLIGHTS:
        return ref.FLIGHTS[key]
    return ref.ROAD.get(key)


class _Costs:
    """Per-day ranges, plus which sources fed them and whether any is rough."""

    def __init__(self, inp, guided):
        self.inp, self.guided = inp, guided
        self.sources, self.low = {"fx_nrb"}, False
        self.lux_fallback = set()

    def _use(self, source_id, confidence=None):
        self.sources.add(source_id)
        if source_id == "estimate" or confidence == "low":
            self.low = True

    def day(self, spec):
        tier, group, n = self.inp["tier"], self.inp["group"], self.inp["travellers"]
        p, alt = spec["place"], spec["alt"]
        zone = pricing.zone(p)
        if alt is not None:
            for s in ref.TEAHOUSE_SOURCES:
                self._use(s)
        else:
            self._use(ref.LODGING_SOURCE[zone])
            self._use(ref.FOOD_SOURCE[zone])
        stay_tier = _stay_tier(spec, tier)
        if stay_tier != tier and spec["stay"]:
            self.lux_fallback.add(spec["trek"]["name"])
        stay = pricing.stay(p, stay_tier, n, alt) if spec["stay"] else (0, 0)
        food = pricing.food(p, tier, alt)
        local = (0, 0)
        if spec["local"]:
            local = pricing.local(p, tier)
            self._use(ref.LOCAL_SOURCE[zone])
        transport = (0, 0)
        for part in _parts(spec["transfer"]):
            f = pricing.fare(part, group, tier, n)
            if f is None:
                f = pricing.fallback_fare(part, tier, group)
                self._use("estimate")
            else:
                src = _fare_source(part)
                self._use(src["source"], src.get("confidence"))
            transport = pricing.add(transport, f)
        guide = (0, 0)
        trek = spec["trek"]
        if trek and spec["guided"] and trek["id"] in self.guided:
            guide = pricing.guide(1, n)
            self._use(ref.GUIDE_SOURCE)
        if trek and spec["guided"] and self.inp["porter"]:
            guide = pricing.add(guide, pricing.porter(1, n))
            self._use(ref.GUIDE_SOURCE)
        return {"stay": stay, "food": food, "local": local, "transport": transport, "guide": guide}


def _permits(route, group):
    """Permits for trek blocks (from their table) and ordinary stops (by place)."""
    codes = []
    for p in route:
        if p.get("trek"):
            codes += treks.TREKS[p["trek"]]["permits"]
    plain = [p for p in route if not p.get("trek")]
    codes += [r["code"] for r in rules.permits_for(plain, group) if r["code"] != "tims"]
    rows = []
    for code in dict.fromkeys(codes):
        r = ref.PERMITS[code]
        rows.append({"code": code, "name": r["name"], "fee_npr": r["fee"][group], "note": r["note"],
                     "source": pricing.source(r["source"]), "confidence": r.get("confidence")})
    if group != "nepali" and ref.TIMS_REGIONS & set(codes):
        rows.append({"code": "tims", "name": ref.TIMS["name"], "fee_npr": ref.TIMS["fee"][group],
                     "note": ref.TIMS["note"], "source": pricing.source(ref.TIMS["source"]),
                     "confidence": ref.TIMS.get("confidence")})
    return rows


def _brief(p):
    return {"id": p.get("id"), "name": p["name"], "district": p.get("district", ""),
            "category": p.get("category", ""), "lat": p.get("lat"), "lon": p.get("lon")}


def _list(r):
    return [int(r[0]), int(r[1])]


def build_plan(req):
    inp = _parse(req or {})
    warnings, tips = [], []
    start = data.HUBS[inp["start"]]
    tier, group, month = inp["tier"], inp["group"], inp["month"]

    places = _resolve(inp["place_ids"], warnings)
    if not places and not inp["treks"] and inp["interests"]:
        places = _pick_by_interest(inp, start)
    matched = treks.match(places)
    trek_ids = list(dict.fromkeys(inp["treks"] + list(matched)))
    if len(trek_ids) > MAX_TREKS:
        raise ValueError(f"Choose at most {MAX_TREKS} treks; your places cover {len(trek_ids)}.")
    on_trek = {p["id"] for ps in matched.values() for p in ps}
    stops = [p for p in places if p["id"] not in on_trek] + [_block(t, matched.get(t, [])) for t in trek_ids]
    if not stops:
        raise ValueError("Pick at least one place, trek or interest to plan a trip.")

    route = routing.order_route(start, stops)
    route, nights, extra_acc, extra_end = _fit(start, route, inp, warnings)
    specs = _plan_days(start, route, nights, inp, extra_acc, extra_end)
    assert len(specs) == inp["days"], (len(specs), inp["days"])
    blocks = [p for p in route if p.get("trek")]

    # Guide and porter
    guided = set()
    for b in blocks:
        t = treks.TREKS[b["trek"]]
        if t["guide_required"] and group != "nepali":
            guided.add(b["trek"])
            if inp["guide"] is False:
                warnings.append(f"{t['name']}: foreign trekkers must hire a licensed guide here "
                                "(rule since April 2023), so the guide stays in the costs.")
        elif inp["guide"]:
            guided.add(b["trek"])

    # Days with cost ranges
    costs = _Costs(inp, guided)
    days = []
    for spec in specs:
        parts = costs.day(spec)
        total = pricing.add(*parts.values())
        p = spec["place"]
        days.append({
            "day": len(days) + 1, "place": _brief(p), "kind": spec["kind"], "title": spec["title"],
            "transfer": routing.public(spec["transfer"]), "activities": spec["acts"],
            "stay": _stay(spec, tier) if spec["stay"] else None,
            "eat": None if spec["alt"] is not None else _eat(p, len(days)),
            "trek": spec["trek"],
            "cost": pricing.mid(total),
            "cost_parts": {k: pricing.mid(v) for k, v in parts.items()},
            "cost_range": _list(total),
            "cost_parts_range": {k: _list(v) for k, v in parts.items()},
        })

    # Warnings
    for name in sorted(costs.lux_fallback):
        warnings.append(f"{name}: there are no luxury lodges on most of this trail, so trek nights "
                        "are priced as the best ordinary teahouses.")
    for p in route:
        if rules.in_season(p, month) is False:
            best = ", ".join(MONTHS[m] for m in p["season_months"])
            warnings.append(f"{p['name']} is outside its best season in {MONTHS[month]} (best: {best}).")
    if month in (6, 7, 8) and any(p["access_type"] in ("Trek", "Road+Hike", "Fly-in") for p in route):
        warnings.append("June-August is monsoon: expect landslides on roads, leeches on trails "
                        "and cancelled mountain flights.")
    if month in MONSOON_MONTHS:
        roads = [f"{x['from']}–{x['to']}" for s in specs for x in _parts(s["transfer"])
                 if x.get("monsoon_risk") and "flight" not in (x.get("mode") or "").lower()]
        for road in dict.fromkeys(roads):
            warnings.append(f"The {road} road is prone to monsoon landslides (Jun-Sep): "
                            "start early and keep a spare day.")
    high = any(rules.is_high_altitude(p) for p in route if not p.get("trek")) or \
        any(treks.max_alt(b["trek"]) > 3000 for b in blocks)
    if month in (12, 1, 2) and high:
        warnings.append("Dec-Feb is very cold at altitude and high passes may be closed by snow.")

    # Tips
    tips.append("Carry cash in NPR: ATMs are scarce outside cities and trekking regions.")
    tips.append("Buy a local SIM (Ncell or NTC) with your passport for maps and calls.")
    all_parts = [x for s in specs for x in _parts(s["transfer"])]
    if any("bus" in (x.get("mode") or "") for x in all_parts):
        tips.append("Tourist buses leave around 7:00; book a day ahead in Thamel or Lakeside.")
    if high:
        tips.append("Above 3,000 m climb no more than 500 m per night; descend at the first sign of altitude sickness.")
    if any("flight" in (x.get("mode") or "").lower() for x in all_parts):
        tips.append("Book the first morning flight: afternoon winds often cancel mountain flights.")
    if month in (9, 10, 11):
        tips.append("Dashain and Tihar (Oct-Nov) fill buses and flights: book transport early.")
    permits = _permits(route, group)
    for pm in permits:
        costs._use(pm["source"]["id"], pm.get("confidence"))
    if group != "nepali" and any(p["code"] in ref.TIMS_REGIONS for p in permits):
        tips.append("Foreign trekkers in most national parks need a licensed guide (rule since 2023).")

    # Totals
    keys = ("stay", "food", "local", "transport", "guide")
    rng = {k: pricing.add(*[tuple(d["cost_parts_range"][k]) for d in days]) for k in keys}
    permit_total = sum(p["fee_npr"] for p in permits)
    rng["permits"] = (permit_total, permit_total)
    rng["per_person"] = pricing.add(*[rng[k] for k in keys + ("permits",)])
    rng["total"] = pricing.scale(rng["per_person"], inp["travellers"])
    per_person = pricing.mid(rng["per_person"])
    legacy = {k: pricing.mid(rng[k]) for k in keys}
    includes = ["Rooms", "Meals", "Local transport and entry tickets on sightseeing days",
                "The transfers listed day by day", "The permits listed"]
    if guided:
        includes.append("Licensed guide on trek days")
    if inp["porter"] and blocks:
        includes.append("Porter on trek days (one per two travellers)")

    route_out = []
    for p, n in zip(route, nights):
        if p.get("trek"):
            n = sum(1 for d in days if d["trek"] and d["trek"]["id"] == p["trek"])
            route_out.append(dict(_brief(dict(p, **p["loc"])), nights=n, access="Trek", trek=p["trek"],
                                  place_ids=[x["id"] for x in p["places"]]))
        else:
            route_out.append(dict(_brief(p), nights=n, access=p["access_type"]))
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
        "treks": [{"id": b["trek"], "name": b["name"],
                   "guide_required": treks.TREKS[b["trek"]]["guide_required"],
                   "guide_included": b["trek"] in guided, "max_alt": treks.max_alt(b["trek"]),
                   "permits": list(treks.TREKS[b["trek"]]["permits"]),
                   "source": pricing.source(treks.TREKS[b["trek"]]["source"])} for b in blocks],
        "permits": permits,
        "warnings": warnings,
        "tips": tips,
        "costs": {**legacy, "permits": permit_total, "per_person": per_person,
                  "total": per_person * inp["travellers"], "currency": "NPR",
                  "range": {k: _list(v) for k, v in rng.items()},
                  "usd_npr": ref.USD_NPR, "checked": ref.CHECKED,
                  "includes": includes, "excludes": EXCLUDES,
                  "sources": [pricing.source(s) for s in sorted(costs.sources)],
                  "low_confidence": costs.low},
        "inputs": inp,
    }
