"""Mountain-flight risk from an hourly forecast.

STOL flights to Lukla, Jomsom and the other hill airstrips fly by sight, mostly in
the morning before cloud builds up. The score looks only at 06:00-11:00 local
time and explains itself: every reason names the hour and the value."""

MORNING = range(6, 12)  # 06:00 .. 11:00 inclusive

AIRSTRIPS = {  # name -> (lat, lon)
    "lukla": (27.6869, 86.7297),
    "jomsom": (28.7804, 83.7230),
    "juphal": (28.9627, 82.8191),
    "simikot": (29.9711, 81.8189),
    "talcha": (29.5500, 82.1600),
    "suketar": (27.3546, 87.7933),
}

HIGH = {"cloud_low": 70, "visibility_m": 5000, "gust_kmh": 40, "precip_mm": 2}
MEDIUM = {"cloud_low": 40, "visibility_m": 8000, "gust_kmh": 25}


def airstrip_in(mode):
    """'flight to Lukla' / 'flight from Jomsom' -> ('lukla', (lat, lon)), else None."""
    text = (mode or "").lower()
    for name, coords in AIRSTRIPS.items():
        if name in text:
            return name, coords
    return None


def _hits(h):
    """(level, reason) pairs this hour triggers."""
    t = h["time"].strftime("%H:%M")
    out = []
    cl, vis, gust, rain = h.get("cloud_low"), h.get("visibility_m"), h.get("gust_kmh"), h.get("precip_mm")
    if cl is not None and cl >= HIGH["cloud_low"]:
        out.append(("high", f"low cloud {cl:.0f}% at {t}"))
    elif cl is not None and cl >= MEDIUM["cloud_low"]:
        out.append(("medium", f"low cloud {cl:.0f}% at {t}"))
    if vis is not None and vis < HIGH["visibility_m"]:
        out.append(("high", f"visibility {vis / 1000:.1f} km at {t}"))
    elif vis is not None and vis < MEDIUM["visibility_m"]:
        out.append(("medium", f"visibility {vis / 1000:.1f} km at {t}"))
    if gust is not None and gust > HIGH["gust_kmh"]:
        out.append(("high", f"gusts {gust:.0f} km/h at {t}"))
    elif gust is not None and gust > MEDIUM["gust_kmh"]:
        out.append(("medium", f"gusts {gust:.0f} km/h at {t}"))
    if rain is not None and rain >= HIGH["precip_mm"]:
        out.append(("high", f"rain {rain:.1f} mm/h at {t}"))
    return out


def risk(hours):
    """hours: one day's hourly dicts (time, cloud_low, visibility_m, gust_kmh, precip_mm)."""
    morning = [h for h in hours if h.get("time") is not None and h["time"].hour in MORNING]
    if not morning:
        return {"level": "unknown", "reasons": ["no forecast for the morning"]}
    hits = [x for h in morning for x in _hits(h)]
    level = "high" if any(l == "high" for l, _ in hits) else "medium" if hits else "low"
    reasons, seen = [], set()
    for l, reason in hits:  # first hour per kind, at the winning level
        kind = reason.split(" ")[0] + reason.split(" ")[1]
        if l == level and kind not in seen:
            seen.add(kind)
            reasons.append(reason)
    return {"level": level, "reasons": reasons}
