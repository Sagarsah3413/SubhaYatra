"""BIPAD (NDRRMA) disaster portal: recent landslide and flood incidents with coordinates.

Public, keyless v1 API. Hazard ids: 17 = landslide, 11 = flood."""

from datetime import datetime, timedelta

from .http import get, to_utc_naive

API = "https://bipadportal.gov.np/api/v1/incident/"
HAZARDS = {17: "landslide", 11: "flood"}


def parse(payload, hazard="landslide"):
    out = []
    for r in (payload or {}).get("results", []):
        point = r.get("point") or {}
        coords = point.get("coordinates") if isinstance(point, dict) else None
        when = r.get("incidentOn") or r.get("reportedOn")
        if not coords or len(coords) < 2 or not when:
            continue
        out.append({
            "source": "bipad",
            "url": f"https://bipadportal.gov.np/incidents/?id={r.get('id')}",
            "published_at": to_utc_naive(when),
            "hazard": hazard,
            "lat": float(coords[1]),
            "lon": float(coords[0]),
            "title": r.get("title") or "",
        })
    return out


def fetch(days=3, limit=100):
    since = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
    items = []
    for hid, name in HAZARDS.items():
        resp = get(API, params={"hazard": hid, "limit": limit, "ordering": "-incident_on",
                                "incident_on__gt": since})
        items += parse(resp.json(), hazard=name)
    return items
