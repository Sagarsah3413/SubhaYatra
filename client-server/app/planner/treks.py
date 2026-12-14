"""Curated classic treks, stage by stage.

Each stage is one night: the village slept in, its sleeping altitude (m),
typical walking hours and kind (`walk`, `acclimatise` or `side_trip`). `top`
is the high point of the day when it is well above the sleeping altitude.
Altitudes are the common figures across the operator itineraries cited in
`source`; published figures differ by up to ~150 m.

`access_in` is the transfer from where the trip arrives (a hub or trailhead
key) to the first stage; `access_out` the transfer from the last stage back
out. Both are keys for `routing.segment`. `start_alt` is the altitude of the
night before stage one (the trailhead or arrival town).

Acclimatisation rule checked by `altitude_problems`: above 3,000 m no stage
gains more than 500 m of sleeping altitude, except the standard long days
listed in `altitude_exceptions` (stage indexes), which every published
itinerary of that trek shares and which are followed by a rest day or a
short day.
"""

import re

from .reference import CHECKED, PERMITS

MAX_GAIN_M = 500
GAIN_FLOOR_M = 3000


def _s(village, alt, hours, kind="walk", note="", top=None):
    out = {"village": village, "alt": alt, "hours": hours, "kind": kind, "note": note}
    if top:
        out["top"] = top
    return out


_PEAK = {3, 4, 5, 10, 11}

TREKS = {
    "ebc": {
        "name": "Everest Base Camp", "region": "Khumbu",
        "place_ids": {1, 50},
        "keywords": ("everest base camp", "kala patthar", "gorak shep", "lobuche",
                     "dingboche", "tengboche"),
        "districts": ("solukhumbu",),
        "access_in": ("kathmandu", "lukla"), "access_out": ("lukla", "kathmandu"),
        "start_alt": 2860,
        "stages": [
            _s("Phakding", 2610, 3, note="Walk down from Lukla (2,860 m) after the flight."),
            _s("Namche Bazaar", 3440, 6),
            _s("Namche Bazaar", 3440, 3, "acclimatise",
               "Hike to the Everest View Hotel (about 3,880 m) and sleep low.", top=3880),
            _s("Tengboche", 3860, 5),
            _s("Dingboche", 4410, 5),
            _s("Dingboche", 4410, 3, "acclimatise",
               "Climb Nangkartshang (about 5,080 m) and come back down.", top=5080),
            _s("Lobuche", 4940, 5),
            _s("Gorak Shep", 5164, 7, "side_trip",
               "Walk on to Everest Base Camp (5,364 m) and back.", top=5364),
            _s("Pheriche", 4371, 7, note="Kala Patthar (5,545 m) at dawn, then down.", top=5545),
            _s("Namche Bazaar", 3440, 7),
            _s("Lukla", 2860, 7),
        ],
        "altitude_exceptions": {1, 4, 6},
        "permits": ("sagarmatha", "khumbu"),
        "best_months": _PEAK,
        "source": "ebc_teahouse",
    },
    "gokyo": {
        "name": "Gokyo Lakes", "region": "Khumbu",
        "place_ids": {49},
        "keywords": ("gokyo", "machhermo"),
        "districts": ("solukhumbu",),
        "access_in": ("kathmandu", "lukla"), "access_out": ("lukla", "kathmandu"),
        "start_alt": 2860,
        "stages": [
            _s("Phakding", 2610, 3, note="Walk down from Lukla (2,860 m) after the flight."),
            _s("Namche Bazaar", 3440, 6),
            _s("Namche Bazaar", 3440, 3, "acclimatise",
               "Hike to the Everest View Hotel (about 3,880 m) and sleep low.", top=3880),
            _s("Dole", 4038, 6),
            _s("Machhermo", 4470, 4),
            _s("Gokyo", 4790, 4),
            _s("Gokyo", 4790, 4, "side_trip",
               "Gokyo Ri (5,357 m) at dawn; the fourth and fifth lakes if time allows.",
               top=5357),
            _s("Dole", 4038, 6),
            _s("Namche Bazaar", 3440, 5),
            _s("Lukla", 2860, 7),
        ],
        "altitude_exceptions": {1, 3},
        "permits": ("sagarmatha", "khumbu"),
        "best_months": _PEAK,
        "source": "trek_gokyo",
    },
    "abc": {
        "name": "Annapurna Base Camp", "region": "Annapurna",
        "place_ids": set(),
        "keywords": ("annapurna base camp", "annapurna sanctuary",
                     "machhapuchhre base camp", "chhomrong"),
        "districts": ("kaski",),
        "access_in": ("pokhara", "nayapul"), "access_out": ("nayapul", "pokhara"),
        "start_alt": 1070,
        "stages": [
            _s("Ghandruk", 1940, 5),
            _s("Chhomrong", 2170, 5),
            _s("Bamboo", 2310, 5),
            _s("Deurali", 3230, 5),
            _s("Machhapuchhre Base Camp", 3700, 3),
            _s("Annapurna Base Camp", 4130, 2, note="Sunrise on the Annapurna I face."),
            _s("Bamboo", 2310, 7),
            _s("Jhinu Danda", 1780, 5, note="Hot springs by the river."),
        ],
        "altitude_exceptions": {3},
        "permits": ("acap",),
        "best_months": _PEAK,
        "source": "trek_abc",
    },
    "poon_hill": {
        "name": "Ghorepani Poon Hill", "region": "Annapurna",
        "place_ids": set(),
        "keywords": ("poon hill", "ghorepani"),
        "districts": ("myagdi", "kaski", "parbat"),
        "access_in": ("pokhara", "nayapul"), "access_out": ("nayapul", "pokhara"),
        "start_alt": 1070,
        "stages": [
            _s("Ulleri", 1960, 5),
            _s("Ghorepani", 2860, 5),
            _s("Tadapani", 2630, 7, note="Poon Hill (3,210 m) at dawn, then east.", top=3210),
            _s("Ghandruk", 1940, 3),
        ],
        "altitude_exceptions": set(),
        "permits": ("acap",),
        "best_months": {2, 3, 4, 5, 10, 11, 12},
        "source": "trek_poon",
    },
    "mardi": {
        "name": "Mardi Himal", "region": "Annapurna",
        "place_ids": set(),
        "keywords": ("mardi",),
        "districts": ("kaski",),
        "access_in": ("pokhara", "kande"), "access_out": ("kande", "pokhara"),
        "start_alt": 1770,
        "stages": [
            _s("Forest Camp", 2550, 5),
            _s("Low Camp", 2970, 4),
            _s("High Camp", 3580, 4),
            _s("Siding", 1750, 8, "side_trip",
               "Mardi Himal viewpoint (about 4,200 m) at dawn, then down to Siding; "
               "jeep back to Pokhara from there.", top=4200),
        ],
        "altitude_exceptions": {2},
        "permits": ("acap",),
        "best_months": _PEAK,
        "source": "trek_mardi",
    },
    "annapurna_circuit": {
        "name": "Annapurna Circuit", "region": "Annapurna",
        "place_ids": {796},
        "keywords": ("annapurna circuit", "thorong", "manang"),
        "districts": ("manang",),
        "access_in": ("besisahar", "chame"), "access_out": ("jomsom", "pokhara"),
        "start_alt": 2670,
        "stages": [
            _s("Upper Pisang", 3300, 5),
            _s("Manang", 3540, 6, note="High route via Ghyaru and Ngawal."),
            _s("Manang", 3540, 4, "acclimatise",
               "Hike towards Ice Lake (about 4,600 m) or Gangapurna viewpoint, sleep in Manang.",
               top=4600),
            _s("Yak Kharka", 4018, 4),
            _s("Thorong Phedi", 4450, 4),
            _s("Muktinath", 3800, 9, note="Cross Thorong La (5,416 m); start before dawn.",
               top=5416),
            _s("Jomsom", 2720, 3, note="Walk or shared jeep down the Kali Gandaki."),
        ],
        "altitude_exceptions": {0},
        "permits": ("acap",),
        "best_months": {3, 4, 5, 10, 11},
        "source": "ac_cost",
    },
    "langtang": {
        "name": "Langtang Valley", "region": "Langtang",
        "place_ids": {415, 474, 476, 603},
        "keywords": ("langtang", "kyanjin"),
        "districts": ("rasuwa",),
        "access_in": ("kathmandu", "syabrubesi"), "access_out": ("syabrubesi", "kathmandu"),
        "start_alt": 1500,
        "stages": [
            _s("Lama Hotel", 2470, 6),
            _s("Langtang village", 3430, 5),
            _s("Kyanjin Gompa", 3830, 3),
            _s("Kyanjin Gompa", 3830, 5, "acclimatise",
               "Climb Kyanjin Ri (about 4,770 m) and come back down.", top=4770),
            _s("Lama Hotel", 2470, 6),
            _s("Syabrubesi", 1500, 5),
        ],
        "altitude_exceptions": {1},
        "permits": ("langtang",),
        "best_months": _PEAK,
        "source": "trek_langtang",
    },
    "manaslu": {
        "name": "Manaslu Circuit", "region": "Manaslu",
        "place_ids": set(),
        "keywords": ("manaslu", "samagaun", "samagaon", "larkya"),
        "districts": ("gorkha",),
        "access_in": ("kathmandu", "machhakhola"), "access_out": ("dharapani", "besisahar"),
        "start_alt": 930,
        "stages": [
            _s("Jagat", 1340, 6),
            _s("Deng", 1804, 6),
            _s("Namrung", 2630, 6),
            _s("Lho", 3180, 4),
            _s("Samagaun", 3530, 3),
            _s("Samagaun", 3530, 5, "acclimatise",
               "Hike towards Manaslu Base Camp or Pungyen Gompa (about 4,000 m).",
               top=4000),
            _s("Samdo", 3860, 4),
            _s("Dharamsala (Larkya Phedi)", 4460, 4),
            _s("Bimthang", 3720, 9, note="Cross Larkya La (5,106 m); start before dawn.",
               top=5106),
            _s("Tilije", 2300, 6),
            _s("Dharapani", 1860, 3, note="Jeep out to Besisahar."),
        ],
        "altitude_exceptions": {3, 7},
        "permits": ("manaslu", "acap"),
        "best_months": {3, 4, 5, 10, 11},
        "source": "trek_manaslu",
    },
    "upper_mustang": {
        "name": "Upper Mustang", "region": "Mustang",
        "place_ids": {800},
        "keywords": ("lo manthang", "upper mustang"),
        "districts": ("mustang",),
        "access_in": ("pokhara", "jomsom"), "access_out": ("jomsom", "pokhara"),
        "start_alt": 2720,
        "stages": [
            _s("Kagbeni", 2847, 4),
            _s("Chele", 3050, 6),
            _s("Syangboche", 3475, 6),
            _s("Tsarang", 3620, 6, note="Via Ghami."),
            _s("Lo Manthang", 3840, 4),
            _s("Lo Manthang", 3840, 5, "side_trip",
               "Chhoser cave dwellings and the walled city by day.", top=4000),
            _s("Ghami", 3520, 6),
            _s("Chele", 3050, 6),
            _s("Jomsom", 2720, 6, note="Via Kagbeni; jeeps run part of this road."),
        ],
        "altitude_exceptions": set(),
        "permits": ("upper_mustang", "acap"),
        "best_months": {3, 4, 5, 6, 7, 8, 9, 10, 11},
        "source": "trek_mustang",
    },
    "rara": {
        "name": "Rara Lake", "region": "Karnali",
        "place_ids": {962},
        "keywords": ("rara",),
        "districts": ("mugu",),
        "access_in": ("nepalgunj", "talcha"), "access_out": ("talcha", "nepalgunj"),
        "start_alt": 2720,
        "stages": [
            _s("Rara Lake", 2990, 3, note="Walk from Talcha airstrip after the flight."),
            _s("Rara Lake", 2990, 5, "side_trip",
               "Walk round the lake or up Murma Top (about 3,700 m).", top=3700),
            _s("Talcha", 2720, 3, note="Walk back for the next morning's flight."),
        ],
        "altitude_exceptions": set(),
        "permits": ("rara",),
        "best_months": {4, 5, 6, 9, 10, 11},
        "source": "trek_rara",
    },
}

for _t in TREKS.values():
    _t["guide_required"] = any(PERMITS[p]["guide_required"] for p in _t["permits"])
    _t["checked"] = CHECKED


def altitude_problems(trek_id):
    t = TREKS[trek_id]
    out, prev = [], t["start_alt"]
    for i, s in enumerate(t["stages"]):
        gain = s["alt"] - prev
        if s["alt"] > GAIN_FLOOR_M and gain > MAX_GAIN_M and i not in t["altitude_exceptions"]:
            out.append(f"{t['name']}: stage {i + 1} to {s['village']} gains {gain} m")
        prev = s["alt"]
    return out


def _words(text):
    return (text or "").lower()


def _in_districts(place, districts):
    d = _words(place.get("district"))
    return any(re.search(rf"\b{re.escape(x)}\b", d) for x in districts)


def _keyword_hit(place, keywords):
    name = _words(place.get("name"))
    return any(re.search(rf"\b{re.escape(k)}\b", name) for k in keywords)


def match(places):
    """Group places by the trek they belong to: id first, then name keyword
    within the trek's districts. Order follows the first place of each trek."""
    out = {}
    for p in places:
        tid = next((k for k, t in TREKS.items() if p.get("id") in t["place_ids"]), None)
        if tid is None:
            tid = next((k for k, t in TREKS.items()
                        if _in_districts(p, t["districts"]) and _keyword_hit(p, t["keywords"])),
                       None)
        if tid:
            out.setdefault(tid, []).append(p)
    return out


def max_alt(trek_id):
    return max(max(s["alt"], s.get("top", 0)) for s in TREKS[trek_id]["stages"])


def summary():
    return [{"id": k, "name": t["name"], "region": t["region"], "days": len(t["stages"]),
             "max_alt": max_alt(k), "guide_required": t["guide_required"],
             "best_months": sorted(t["best_months"]), "permits": list(t["permits"])}
            for k, t in TREKS.items()]
