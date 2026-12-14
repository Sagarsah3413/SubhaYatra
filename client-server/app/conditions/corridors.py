"""Highway corridors as polylines, a gazetteer of places, and geometry helpers.

Corridor waypoints are towns and known trouble spots along each highway, in
road order (approximate coordinates, good to ~1-2 km, which is well inside the
5 km matching buffer)."""

import math
import re
from functools import lru_cache

CORRIDORS = {
    "prithvi": {
        "name": "Prithvi Highway (Kathmandu–Mugling–Pokhara)",
        "aliases": ["prithvi highway", "prithvi rajmarg", "nagdhunga-mugling", "nagdhunga-muglin",
                    "malekhu-mugling", "malekhu-muglin", "mugling-malekhu", "muglin-malekhu",
                    "naubise-mugling", "mugling-pokhara"],
        "points": [(27.6966, 85.2142, "Nagdhunga"), (27.7283, 85.1070, "Naubise"),
                   (27.7869, 84.9800, "Galchhi"), (27.8190, 84.8890, "Gajuri"),
                   (27.8180, 84.8330, "Malekhu"), (27.8100, 84.8050, "Krishnabhir"),
                   (27.8170, 84.7500, "Benighat"), (27.8000, 84.6800, "Jawang Khola"),
                   (27.7950, 84.6200, "Fishling"), (27.8760, 84.5650, "Kurintar"),
                   (27.8540, 84.5600, "Mugling"), (27.8950, 84.5300, "Abukhaireni"),
                   (27.9640, 84.4120, "Dumre"), (27.9700, 84.2700, "Damauli"),
                   (28.2096, 83.9856, "Pokhara")],
    },
    "mugling_narayangadh": {
        "name": "Mugling–Narayangadh road",
        "aliases": ["narayangadh-mugling", "narayangadh-muglin", "narayanghat-mugling",
                    "narayanghat-muglin", "mugling-narayangadh", "muglin-narayangadh",
                    "mugling-narayanghat", "muglin-narayanghat"],
        "points": [(27.8540, 84.5600, "Mugling"), (27.8250, 84.5250, "Tuin Khola"),
                   (27.7800, 84.4800, "Jalbire"), (27.7400, 84.4500, "Kalikhola"),
                   (27.7000, 84.4300, "Narayangadh")],
    },
    "mahendra": {
        "name": "Mahendra (East–West) Highway",
        "aliases": ["mahendra highway", "mahendra rajmarg", "east-west highway", "east west highway"],
        "points": [(26.6550, 88.1600, "Kakarbhitta"), (26.6630, 87.2780, "Itahari"),
                   (26.7200, 86.4800, "Lahan"), (26.9900, 85.8900, "Bardibas"),
                   (27.1600, 84.9800, "Simara"), (27.4280, 85.0320, "Hetauda"),
                   (27.7000, 84.4300, "Narayangadh"), (27.6000, 83.8500, "Daunne"),
                   (27.7000, 83.4500, "Butwal"), (27.8700, 82.5300, "Lamahi"),
                   (28.2000, 81.6900, "Kohalpur"), (28.6400, 81.2800, "Chisapani"),
                   (28.8000, 80.5500, "Attariya"), (28.9600, 80.1800, "Mahendranagar")],
    },
    "siddhartha": {
        "name": "Siddhartha Highway (Butwal–Pokhara)",
        "aliases": ["siddhartha highway", "siddhartha rajmarg", "palpa-butwal", "butwal-palpa"],
        "points": [(27.7000, 83.4500, "Butwal"), (27.7600, 83.4700, "Siddhababa"),
                   (27.8700, 83.5500, "Tansen"), (27.9800, 83.7700, "Waling"),
                   (28.1000, 83.8700, "Syangja"), (28.2096, 83.9856, "Pokhara")],
    },
    "araniko": {
        "name": "Araniko Highway (Kathmandu–Kodari)",
        "aliases": ["araniko highway", "arniko highway", "araniko rajmarg", "arniko rajmarg"],
        "points": [(27.7172, 85.3240, "Kathmandu"), (27.6710, 85.4298, "Bhaktapur"),
                   (27.6200, 85.5500, "Dhulikhel"), (27.6400, 85.7100, "Dolalghat"),
                   (27.7900, 85.8900, "Barhabise"), (27.9500, 85.9400, "Tatopani"),
                   (27.9700, 85.9600, "Kodari")],
    },
    "pasang_lhamu": {
        "name": "Pasang Lhamu Highway (Kathmandu–Trishuli–Rasuwagadhi)",
        "aliases": ["pasang lhamu highway", "pasang lhamu", "galchhi-trishuli", "trishuli-mailung",
                    "trishuli-syabrubesi", "rasuwagadhi road"],
        "points": [(27.7400, 85.3000, "Kathmandu"), (27.8000, 85.2400, "Ranipauwa"),
                   (27.9000, 85.1500, "Trishuli"), (27.9700, 85.1800, "Betrawati"),
                   (28.1100, 85.3000, "Dhunche"), (28.1600, 85.3400, "Syabrubesi"),
                   (28.2700, 85.3800, "Rasuwagadhi")],
    },
    "bp": {
        "name": "BP Highway (Dhulikhel–Sindhuli–Bardibas)",
        "aliases": ["bp highway", "b.p. highway", "b p highway", "bp rajmarg", "banepa-sindhuli",
                    "dhulikhel-sindhuli"],
        "points": [(27.6200, 85.5500, "Dhulikhel"), (27.5500, 85.6000, "Bhakunde"),
                   (27.4300, 85.8300, "Nepalthok"), (27.3400, 86.0000, "Khurkot"),
                   (27.2100, 85.9200, "Sindhuli"), (26.9900, 85.8900, "Bardibas")],
    },
    "beni_jomsom": {
        "name": "Pokhara–Beni–Jomsom road",
        "aliases": ["beni-jomsom", "beni jomsom", "pokhara-baglung", "pokhara-beni", "jomsom road",
                    "beni-jomsom-korala"],
        "points": [(28.2096, 83.9856, "Pokhara"), (28.2200, 83.7000, "Kushma"),
                   (28.2700, 83.5900, "Baglung"), (28.3500, 83.5700, "Beni"),
                   (28.4900, 83.6500, "Tatopani (Myagdi)"), (28.6000, 83.6400, "Ghasa"),
                   (28.7800, 83.7200, "Jomsom")],
    },
    "karnali": {
        "name": "Karnali Highway (Surkhet–Jumla)",
        "aliases": ["karnali highway", "karnali rajmarg", "surkhet-jumla"],
        "points": [(28.6000, 81.6200, "Surkhet"), (28.8400, 81.7100, "Dailekh"),
                   (29.1400, 81.6200, "Manma"), (29.2000, 81.8800, "Nagma"),
                   (29.2700, 82.1800, "Jumla")],
    },
}

# Planner hub pairs -> corridors the road route follows (both directions).
HUB_LEGS = {
    ("kathmandu", "pokhara"): ["prithvi"],
    ("kathmandu", "chitwan"): ["prithvi", "mugling_narayangadh"],
    ("pokhara", "chitwan"): ["prithvi", "mugling_narayangadh"],
    ("chitwan", "lumbini"): ["mahendra"],
    ("pokhara", "lumbini"): ["siddhartha"],
    ("kathmandu", "biratnagar"): ["bp", "mahendra"],
    ("kathmandu", "bhadrapur"): ["bp", "mahendra"],
    ("chitwan", "nepalgunj"): ["mahendra"],
    ("lumbini", "nepalgunj"): ["mahendra"],
    ("nepalgunj", "dhangadhi"): ["mahendra"],
}

# Extra trouble spots that news names but that are not corridor waypoints.
EXTRA_PLACES = {
    "ghoptebhir": (27.8000, 84.6100), "simaldhara": (27.8050, 84.6300),
    "shitalbazar": (27.8150, 84.7900), "shital bazar": (27.8150, 84.7900),
    "gomti khola": (27.8170, 84.7600), "jyamireghat": (27.8100, 84.7000),
    "jamireghat": (27.8100, 84.7000), "chaukibhir": (27.8050, 84.6900),
    "dharapani": (27.8700, 84.5700), "chalise": (27.8150, 84.8600),
    "chaukidanda": (27.5000, 85.6800), "roshi": (27.5000, 85.6500),
    "siddhababa": (27.7600, 83.4700), "dobhan": (27.7550, 83.4650),
    "kalikhola": (27.7400, 84.4500), "tismarkhani": (27.8150, 84.7300),
    "khahare khola": (27.8400, 84.5400), "namsi": (27.7900, 84.4900),
    "phisling": (27.7950, 84.6200), "jabangkhola": (27.8000, 84.6800),
    "tuinkhola": (27.8250, 84.5250), "rambazar": (28.3300, 84.4300),
    "rukse": (28.5000, 83.6400), "kodari": (27.9700, 85.9600), "liping": (27.9200, 85.9200),
    "larcha": (27.9300, 85.9300), "khurkot": (27.3400, 86.0000), "nepalthok": (27.4300, 85.8300),
    "gangate": (27.5200, 85.1500), "thingan": (27.5000, 85.1200), "baguwa": (27.5600, 85.1800),
    "khursanikhola": (27.6200, 83.9200), "smode": (29.0800, 81.6600), "hulma": (29.1000, 81.6400),
    "gagnekhola": (29.0500, 81.6800), "bokejhunda": (28.1300, 85.3200),
}

_DASHES = re.compile(r"\s*[‐‑‒–—―-]\s*")


def normalise(text):
    """Lowercase and turn every dash variant (with spaces around it) into '-'."""
    return _DASHES.sub("-", text.lower())


def polyline(name):
    return [(lat, lon) for lat, lon, _ in CORRIDORS[name]["points"]]


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _segment_km(lat, lon, a, b):
    # Local equirectangular projection around the point: accurate to <1% at these scales.
    kx = 111.320 * math.cos(math.radians(lat))
    ky = 110.574
    ax, ay = (a[1] - lon) * kx, (a[0] - lat) * ky
    bx, by = (b[1] - lon) * kx, (b[0] - lat) * ky
    dx, dy = bx - ax, by - ay
    seg2 = dx * dx + dy * dy
    t = 0.0 if seg2 == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg2))
    px, py = ax + t * dx, ay + t * dy
    return math.hypot(px, py)


def distance_to_polyline_km(lat, lon, poly):
    if not poly:
        return float("inf")
    if len(poly) == 1:
        return haversine_km(lat, lon, *poly[0])
    return min(_segment_km(lat, lon, poly[i], poly[i + 1]) for i in range(len(poly) - 1))


def corridor_names_for_leg(a, b):
    ka, kb = a.get("key"), b.get("key")
    return HUB_LEGS.get((ka, kb)) or HUB_LEGS.get((kb, ka)) or []


def corridor_for_leg(a, b):
    """Polyline a road leg follows: known hub corridors, else the straight line."""
    names = corridor_names_for_leg(a, b)
    if not names:
        return [(a["lat"], a["lon"]), (b["lat"], b["lon"])]
    poly = []
    for n in names:
        poly += polyline(n)
    return poly


@lru_cache(maxsize=1)
def gazetteer():
    """Lowercased place name -> (lat, lon). Corridor towns and trouble spots win over
    dataset places with the same name."""
    from app.planner.data import all_places
    g = {}
    for p in all_places():
        if p.get("lat") is not None and p.get("lon") is not None:
            g.setdefault(p["name"].lower(), (p["lat"], p["lon"]))
    for c in CORRIDORS.values():
        for lat, lon, town in c["points"]:
            g[town.lower()] = (lat, lon)
    g.update(EXTRA_PLACES)
    return g


@lru_cache(maxsize=1)
def curated_names():
    """Names we trust for fuzzy matching: corridor towns and trouble spots."""
    names = {t.lower() for c in CORRIDORS.values() for _, _, t in c["points"]}
    return names | set(EXTRA_PLACES)
