"""Nepal travel rules: season fit, altitude, permits and NPR cost estimates.

Fees are approximate 2026 figures compiled from Nepal Tourism Board / DNPWC
listings as reported by trekking guides; they change, so the UI labels every
amount an estimate and tells travellers to verify before going.
"""

GROUPS = ("nepali", "saarc", "foreign")
TIERS = ("budget", "mid", "luxury")

# code -> name, fees {foreign, saarc, nepali} in NPR, note, and match rules
# (name keywords and/or districts). A permit matches a place when any keyword
# is in its name, or its district is listed.
PERMITS = {
    "sagarmatha": {
        "name": "Sagarmatha National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Pay at Monjo checkpoint or the NTB office in Kathmandu.",
        "keywords": ("everest", "sagarmatha", "khumbu", "namche", "gokyo", "tengboche", "lukla", "kala patthar"),
        "districts": ("solukhumbu",),
    },
    "khumbu": {
        "name": "Khumbu Pasang Lhamu Rural Municipality fee",
        "fee": {"foreign": 3000, "saarc": 3000, "nepali": 0},
        "note": "Collected at Lukla. Replaces the TIMS card in the Everest region.",
        "keywords": ("everest", "sagarmatha", "khumbu", "namche", "gokyo", "tengboche", "lukla", "kala patthar"),
        "districts": ("solukhumbu",),
    },
    "acap": {
        "name": "Annapurna Conservation Area Permit (ACAP)",
        "fee": {"foreign": 3000, "saarc": 1000, "nepali": 100},
        "note": "Get it at the NTB office in Kathmandu or Pokhara before starting.",
        "keywords": ("annapurna", "ghandruk", "ghorepani", "poon hill", "landruk", "chhomrong", "mardi",
                     "manang", "jomsom", "muktinath", "tilicho", "thorong", "kagbeni", "marpha", "tatopani"),
        "districts": ("manang",),
    },
    "upper_mustang": {
        "name": "Upper Mustang Restricted Area Permit",
        "fee": {"foreign": 67000, "saarc": 67000, "nepali": 0},
        "note": "USD 500 for 10 days via a registered agency (some 2026 sources report USD 50/day). "
                "Minimum 2 trekkers with a licensed guide.",
        "keywords": ("upper mustang", "lo manthang", "lomanthang", "chhoser"),
        "districts": (),
    },
    "langtang": {
        "name": "Langtang National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Pay at Dhunche checkpoint or the NTB office in Kathmandu.",
        "keywords": ("langtang", "gosaikunda", "kyanjin", "helambu"),
        "districts": ("rasuwa",),
    },
    "chitwan": {
        "name": "Chitwan National Park entry",
        "fee": {"foreign": 2000, "saarc": 1000, "nepali": 100},
        "note": "Per day inside the park; usually bundled into safari or jungle-walk prices.",
        "keywords": ("chitwan national park", "sauraha"),
        "districts": (),
    },
    "bardiya": {
        "name": "Bardiya National Park entry",
        "fee": {"foreign": 1500, "saarc": 750, "nepali": 100},
        "note": "Per day inside the park.",
        "keywords": ("bardiya national park",),
        "districts": (),
    },
    "rara": {
        "name": "Rara National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Pay at the park office near Rara Lake.",
        "keywords": ("rara",),
        "districts": ("mugu",),
    },
    "phoksundo": {
        "name": "Shey Phoksundo National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Lower Dolpo; Upper Dolpo needs a separate restricted-area permit.",
        "keywords": ("phoksundo", "dolpo"),
        "districts": ("dolpa",),
    },
    "kanchenjunga": {
        "name": "Kanchenjunga Conservation Area + Restricted Area Permit",
        "fee": {"foreign": 5700, "saarc": 4700, "nepali": 100},
        "note": "Restricted-area part is USD 20/week; agency and licensed guide required.",
        "keywords": ("kanchenjunga",),
        "districts": (),
    },
    "makalu": {
        "name": "Makalu-Barun National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Pay at Num or Seduwa checkpoint.",
        "keywords": ("makalu", "barun"),
        "districts": (),
    },
    "manaslu": {
        "name": "Manaslu Restricted Area Permit + MCAP",
        "fee": {"foreign": 16500, "saarc": 16500, "nepali": 100},
        "note": "USD 100/week (Sep-Nov) plus MCAP NPR 3,000; agency and licensed guide required.",
        "keywords": ("manaslu", "tsum", "samagaun", "sama gaun"),
        "districts": (),
    },
}

# Permits whose regions also need a TIMS card (Everest uses the Khumbu fee instead).
TIMS_REGIONS = {"acap", "langtang", "manaslu", "kanchenjunga", "makalu"}
TIMS = {"code": "tims", "name": "TIMS card (Trekkers' Information Management System)",
        "fee": {"foreign": 2000, "saarc": 1000, "nepali": 0},
        "note": "Issued with your trekking agency or at NTB Kathmandu/Pokhara."}

# Places above ~3,000 m where acclimatisation matters.
HIGH_ALTITUDE_KEYWORDS = (
    "everest", "sagarmatha", "base camp", "gokyo", "kala patthar", "namche", "tengboche",
    "gosaikunda", "kyanjin", "langtang upper", "manang", "tilicho", "thorong", "muktinath",
    "lo manthang", "upper mustang", "phoksundo", "makalu", "kanchenjunga", "mardi himal",
    "annapurna base", "manaslu", "tsum",
)

# Per person per day, NPR: stay, food, local transport/sightseeing.
DAILY = {
    "city":  {"budget": (1500, 1500, 500), "mid": (5000, 3000, 1200), "luxury": (16000, 6000, 3500)},
    "rural": {"budget": (1000, 1200, 300), "mid": (3500, 2500, 800),  "luxury": (10000, 5000, 2500)},
    # Mountain tea houses: cheap rooms, expensive food carried up by porters.
    "mountain": {"budget": (800, 2800, 0), "mid": (2500, 4000, 0), "luxury": (9000, 7000, 0)},
}


def _name(place):
    return (place.get("name") or "").lower()


def in_season(place, month):
    """True/False for a month 1-12, None when unknown (no month or no data)."""
    if not month or not place.get("season_months"):
        return None
    return int(month) in place["season_months"]


def is_high_altitude(place):
    name = _name(place)
    return any(k in name for k in HIGH_ALTITUDE_KEYWORDS)


def _matches(place, rule):
    name = _name(place)
    return place.get("district") in rule["districts"] or any(k in name for k in rule["keywords"])


def permits_for(places, group):
    """Deduplicated permits for a set of places, with fees for the traveller group."""
    group = group if group in GROUPS else "foreign"
    found = []
    for code, rule in PERMITS.items():
        if any(_matches(p, rule) for p in places if p):
            found.append({"code": code, "name": rule["name"],
                          "fee_npr": rule["fee"][group], "note": rule["note"]})
    if group != "nepali" and TIMS_REGIONS & {p["code"] for p in found}:
        found.append({"code": "tims", "name": TIMS["name"],
                      "fee_npr": TIMS["fee"][group], "note": TIMS["note"]})
    return found


CITY_DISTRICTS = ("kathmandu", "lalitpur", "bhaktapur", "kaski", "chitwan", "rupandehi", "morang")


def zone(place):
    """Cost zone: mountain (tea houses), city, or rural."""
    if is_high_altitude(place):
        return "mountain"
    if place.get("key") or place.get("category") == "Urban & Modern Attractions" \
            or place.get("district") in CITY_DISTRICTS:
        return "city"
    if place.get("access_type") in ("Trek", "Fly-in"):
        return "mountain"
    return "rural"


def daily_cost(place, tier, group):
    """Per-person NPR estimate for one day at a place: {stay, food, local}."""
    tier = tier if tier in TIERS else "mid"
    stay, food, local = DAILY[zone(place)][tier]
    if group == "nepali":  # local rates for rooms and transport
        stay, local = int(stay * 0.8), int(local * 0.8)
    return {"stay": stay, "food": food, "local": local}


def leg_cost(leg, tier, group="foreign"):
    """Per-person NPR estimate for one transfer leg."""
    mode = (leg.get("mode") or "").lower()
    hours = leg.get("hours") or 0
    if "flight" in mode:
        # Foreigners pay USD fares on domestic routes; Nepalis/SAARC pay local fares.
        base = 16000 if group == "foreign" else 6500
        return int(base * (1.5 if hours >= 1 else 1))
    if mode == "taxi":
        return int(max(500, hours * 1500) / (1 if tier == "luxury" else 2))
    per_hour = {"budget": 150, "mid": 250, "luxury": 1500}[tier if tier in TIERS else "mid"]
    return int(max(300, hours * per_hour))
