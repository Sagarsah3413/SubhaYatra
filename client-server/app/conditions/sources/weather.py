"""Open-Meteo hourly forecast (keyless): the fields mountain flights and roads care about."""

from datetime import datetime

from .http import get

API = "https://api.open-meteo.com/v1/forecast"
FIELDS = "cloud_cover_low,visibility,wind_gusts_10m,precipitation"


def parse(payload):
    h = (payload or {}).get("hourly") or {}
    times = h.get("time") or []

    def col(name, i):
        vals = h.get(name) or []
        return vals[i] if i < len(vals) else None

    return {"hours": [{
        "time": datetime.fromisoformat(t),           # local Nepal time, naive
        "cloud_low": col("cloud_cover_low", i),
        "visibility_m": col("visibility", i),
        "gust_kmh": col("wind_gusts_10m", i),
        "precip_mm": col("precipitation", i),
    } for i, t in enumerate(times)]}


def fetch(lat, lon, days=7):
    resp = get(API, params={"latitude": round(lat, 2), "longitude": round(lon, 2), "hourly": FIELDS,
                            "forecast_days": days, "timezone": "Asia/Kathmandu"})
    return resp.json()
