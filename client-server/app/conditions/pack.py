"""Trip-pack contents: what to bring, how much cash, who to call.

Everything is derived from the planner's response, so the pack always matches
the route: altitude, season and how many days are beyond reliable ATMs."""

from app.planner import rules

MONSOON = {6, 7, 8, 9}
WINTER = {12, 1, 2}

EMERGENCY = [
    {"name": "Tourist Police", "number": "1144", "note": "English-speaking, 24 hours"},
    {"name": "Police", "number": "100", "note": ""},
    {"name": "Ambulance", "number": "102", "note": ""},
    {"name": "Fire", "number": "101", "note": ""},
    {"name": "Himalayan Rescue Association", "number": "+977-1-4440292",
     "note": "Altitude-sickness advice and aid posts at Pheriche and Manang (seasonal). Check the number before you go."},
]

BASE = [
    "Passport, visa and two photocopies of each",
    "4 passport-size photos (permits and SIM card)",
    "Travel insurance that covers helicopter rescue",
    "Local SIM card (bring your passport to buy it)",
    "Headlamp and spare batteries (power cuts happen)",
    "Water purification tablets or a filter bottle",
    "Power bank",
    "Sunscreen, sunglasses and lip balm",
    "First-aid kit with oral rehydration salts and diarrhoea medicine",
]


def _places(plan):
    out = list(plan.get("route") or [])
    for d in plan.get("dailyPlan") or []:
        if isinstance(d.get("place"), dict):
            out.append(d["place"])
    return out


def _month(plan):
    m = plan.get("month") or (plan.get("inputs") or {}).get("month")
    return int(m) if isinstance(m, int) or (isinstance(m, str) and m.isdigit()) else None


def _high(plan):
    days = plan.get("dailyPlan") or []
    return any(rules.is_high_altitude(p) for p in _places(plan)) or \
        any(d.get("kind") == "acclimatise" for d in days)


def packing_list(plan):
    items = list(BASE)
    places = _places(plan)
    month = _month(plan)
    if _high(plan):
        items += [
            "Down jacket (nights drop below freezing above 3,000 m)",
            "Thermal base layers, warm hat and gloves",
            "Sleeping bag rated to -10 °C (tea-house blankets run out)",
            "Broken-in trekking boots and trekking poles",
            "Ask your doctor about acetazolamide (Diamox) for altitude",
        ]
    elif any(p.get("access") in ("Trek", "Fly-in") or p.get("access_type") in ("Trek", "Fly-in") for p in places):
        items += ["Comfortable walking shoes", "Warm layer for cool hill evenings"]
    if month in MONSOON:
        items += ["Rain jacket and pack cover", "Leech socks and salt for trails",
                  "Dry bags for phone and documents"]
    elif month in WINTER:
        items += ["Warm layers for cold mornings and evenings (fog in the Tarai)"]
    if any("wildlife" in (p.get("category") or "").lower() for p in places):
        items += ["Neutral-coloured clothes for safaris", "Insect repellent"]
    return items


def _remote_days(plan):
    n = 0
    for d in plan.get("dailyPlan") or []:
        p = d.get("place") or {}
        if d.get("trek") or (p and rules.zone(p) == "mountain"):
            n += 1
    return n


def cash_note(plan):
    days = _remote_days(plan)
    costs = plan.get("costs") or {}
    total_days = len(plan.get("dailyPlan") or []) or 1
    per_day = int((costs.get("stay", 0) + costs.get("food", 0) + costs.get("local", 0)) / total_days) if costs else 0
    base = ("ATMs work in Kathmandu, Pokhara, Chitwan and other cities, but often run out before "
            "festivals; carry a backup card.")
    if not days:
        return base + " Most places on this route take cash only, so keep NPR on you."
    need = round(per_day * days * 1.2 / 1000) * 1000 if per_day else None
    amount = f"about NPR {need:,} " if need else ""
    return (f"{days} day(s) of this trip are in the mountains, where ATMs are rare or unreliable. "
            f"Carry {amount}in cash for those days (rooms, meals, hot showers and charging). " + base)
