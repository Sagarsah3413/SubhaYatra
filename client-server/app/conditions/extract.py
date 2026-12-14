"""Turn a news article into road alerts.

classify  -> what the sentence says about a road (trained model, ml/road_model.joblib)
link      -> which highway and which places it names (alias + gazetteer matching)
alerts_from_article -> RoadAlert-shaped dicts, one per non-irrelevant sentence."""

import hashlib
import re
from datetime import datetime, timedelta

from rapidfuzz import fuzz

from . import corridors

ALERT_TTL = timedelta(hours=72)
SNAP_KM = 5             # a place this close to exactly one corridor names that corridor
CARRY_PENALTY = 0.8     # confidence multiplier when the highway comes from the article title
_CLOCK = r"\d{1,2}(?::\d{2})?\s*(?:am|pm|a\.m\.|p\.m\.)"
TIME_WINDOW = re.compile(rf"(?:from|between)\s+{_CLOCK}\s+(?:to|and|until|till|-)\s+{_CLOCK}"
                         rf"|{_CLOCK}\s*[-–]\s*{_CLOCK}|designated closure", re.I)
FUZZY_MIN_LEN = 8       # shorter names must match as whole words
FUZZY_CUTOFF = 88


def _model():
    from ml.train_road_model import load_model
    return load_model()


def classify(sentence):
    model = _model()
    proba = model.predict_proba([sentence])[0]
    i = int(proba.argmax())
    return str(model.classes_[i]), float(proba[i])


def _highway(text):
    """Earliest-mentioned corridor alias in normalised text, or None."""
    best = None
    for key, c in corridors.CORRIDORS.items():
        for alias in c["aliases"]:
            pos = text.find(alias)
            if pos >= 0 and (best is None or pos < best[0] or (pos == best[0] and len(alias) > best[2])):
                best = (pos, key, len(alias))
    return best[1] if best else None


def _places(text):
    g = corridors.gazetteer()
    curated = corridors.curated_names()
    found = []
    for name, (lat, lon) in g.items():
        if len(name) < 4:
            continue
        pos = -1
        m = re.search(r"\b" + re.escape(name) + r"\b", text)
        if m:
            pos = m.start()
        elif name in curated and len(name) >= FUZZY_MIN_LEN and name[:3] in text:
            al = fuzz.partial_ratio_alignment(name, text, score_cutoff=FUZZY_CUTOFF)
            if al is not None:
                pos = al.dest_start
        if pos >= 0:
            found.append((pos, -len(name), name, lat, lon))
    found.sort()
    out, seen = [], set()
    for _, _, name, lat, lon in found:
        if any(name in s for s in seen):   # "tatopani" inside "tatopani (myagdi)" etc.
            continue
        seen.add(name)
        out.append((name.title(), lat, lon))
    return out


def _snap(places):
    """The single corridor every named place lies on (within SNAP_KM), else None."""
    hits = set()
    for _, lat, lon in places:
        near = {k for k in corridors.CORRIDORS
                if corridors.distance_to_polyline_km(lat, lon, corridors.polyline(k)) <= SNAP_KM}
        if len(near) == 1:
            hits |= near
    return hits.pop() if len(hits) == 1 else None


def link(sentence):
    text = corridors.normalise(sentence)
    highway = _highway(text)
    places = _places(text)
    if not highway and places:
        highway = _snap(places)
    if highway:  # prefer places on the named corridor
        poly = corridors.polyline(highway)
        near = [p for p in places if corridors.distance_to_polyline_km(p[1], p[2], poly) <= 15]
        places = near or places
    return {"highway": highway, "places": places}


def content_hash(url, sentence):
    return hashlib.sha1((url + "\n" + sentence).encode("utf-8")).hexdigest()


def alerts_from_article(article, source="news"):
    published = article.get("published_at") or datetime.utcnow()
    title_highway = _highway(corridors.normalise(article.get("title") or ""))
    out = []
    for s in article.get("sentences", []):
        label, conf = classify(s)
        if label == "irrelevant":
            continue
        if label == "blocked" and TIME_WINDOW.search(s):
            label = "timed_closure"  # a scheduled daily closure, passable outside the window
        ln = link(s)
        if not ln["highway"] and not ln["places"] and title_highway:
            # The sentence names no road, but the whole article is about one.
            ln = {"highway": title_highway, "places": []}
            conf *= CARRY_PENALTY
        if not ln["highway"] and not ln["places"]:
            continue  # nothing to place on a map
        lat, lon = (ln["places"][0][1], ln["places"][0][2]) if ln["places"] else (None, None)
        out.append({
            "source": source,
            "url": article.get("url"),
            "published_at": published,
            "status": label,
            "highway": ln["highway"],
            "section": ", ".join(p[0] for p in ln["places"][:3]) or None,
            "lat": lat,
            "lon": lon,
            "confidence": round(conf, 3),
            "sentence": s[:1000],
            "content_hash": content_hash(article.get("url") or "", s),
            "expires_at": published + ALERT_TTL,
        })
    return out
