"""
Map each place in tourism.db to a high-resolution, freely licensed photo from
Wikimedia Commons, and write the mapping to
`datasets/derived/place_images_web.json`.

Only free-licence files hosted on Commons are accepted, and every entry keeps
its author, licence and source page so the site can credit it.

Relevance rules (a wrong photo is worse than no photo):
  1. Wikipedia article match: search "<name> Nepal". Accept the article only if
     its title shares the place's main words AND (when both sides have
     coordinates) it lies within MAX_KM of the place. "List of ..." pages and
     articles outside Nepal are rejected.
  2. Commons file match (fallback): search Commons files for the place name.
     Accept a file only if its title contains the place's main words.
  3. The file must be at least MIN_WIDTH px wide.

Usage (from client-server/):
    .venv/Scripts/python.exe maintenance/fetch_web_images.py            # all places, resumes
    .venv/Scripts/python.exe maintenance/fetch_web_images.py --limit 20  # quick trial
    .venv/Scripts/python.exe maintenance/fetch_web_images.py --refresh   # ignore cache

Network: en.wikipedia.org and commons.wikimedia.org public APIs only.
"""

import argparse
import json
import math
import os
import re
import sqlite3
import sys
import unicodedata
import time
import urllib.parse
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB_PATH = os.path.join(ROOT, "tourism.db")
OUT_PATH = os.path.join(ROOT, "datasets", "derived", "place_images_web.json")

UA = "SubhaYatraImageMapper/1.0 (open-source Nepal travel planner; contact via repository)"
WIKI_API = "https://en.wikipedia.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

MAX_KM = 40          # article coordinates must be this close to the place
MIN_WIDTH = 1000     # reject small originals
LARGE_W = 1920       # hero / gallery size (must be a Wikimedia standard thumbnail width)
CARD_W = 960         # card size (standard widths: 330, 500, 960, 1280, 1920)
WORKERS = 1
REQUEST_GAP = 1.0   # seconds between requests (Wikimedia rate limits)


class LookupFailed(Exception):
    """Network failure: retry this place on the next run instead of caching 'no image'."""

# Nepal bounding box (generous) for articles when the place has no coordinates.
NEPAL_BOX = (26.2, 30.6, 79.9, 88.3)

STOPWORDS = {
    "the", "of", "and", "in", "at", "a", "to", "nepal", "temple", "mandir",
    "lake", "tal", "park", "national", "village", "villages", "viewpoint",
    "viewpoints", "local", "area", "region", "trek", "trekking", "hill",
    "hills", "river", "waterfall", "falls", "micro", "conservation",
    "museum", "gumba", "monastery", "stupa", "durbar", "square", "bazaar",
    "homestay", "homestays", "danda", "khola", "base", "camp", "pokhari",
}


def http_json(url, params, retries=6):
    q = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        time.sleep(REQUEST_GAP)
        try:
            req = urllib.request.Request(q, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            wait = int(exc.headers.get("Retry-After") or 0) or 5 * 2 ** attempt
            print(f"  ~ HTTP {exc.code}, waiting {wait}s", file=sys.stderr)
            time.sleep(min(wait, 120))
        except Exception as exc:
            print(f"  ~ {exc}, retrying", file=sys.stderr)
            time.sleep(5 * 2 ** attempt)
    raise LookupFailed(url)


def words(text):
    plain = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", plain.lower())


def key_words(name):
    """Distinctive words of a place name (outside parentheses), minus generic ones."""
    main = re.sub(r"\(.*?\)", " ", name or "")
    kw = [w for w in words(main) if w not in STOPWORDS and len(w) > 2]
    return kw or [w for w in words(main) if len(w) > 2]


def km(a_lat, a_lon, b_lat, b_lon):
    r = 6371.0
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lon - a_lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def in_nepal(lat, lon):
    return NEPAL_BOX[0] <= lat <= NEPAL_BOX[1] and NEPAL_BOX[2] <= lon <= NEPAL_BOX[3]


def title_matches(kw, title):
    tw = set(words(title))
    return bool(kw) and all(w in tw for w in kw)


def wiki_candidate(place):
    """Return (commons_file_title, source_label) from a matching Wikipedia article, or None."""
    name = re.sub(r"\(.*?\)", " ", place["name"]).strip()
    kw = key_words(place["name"])
    data = http_json(WIKI_API, {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{name} Nepal", "gsrlimit": 5,
        "prop": "pageimages|coordinates", "piprop": "name", "pilicense": "free",
        "colimit": 20,
    })
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        title = p.get("title", "")
        if title.lower().startswith(("list of", "lists of")) or not p.get("pageimage"):
            continue
        if not title_matches(kw, title):
            continue
        coords = (p.get("coordinates") or [{}])[0]
        lat, lon = coords.get("lat"), coords.get("lon")
        if lat is not None:
            if place["lat"] is not None and km(place["lat"], place["lon"], lat, lon) > MAX_KM:
                continue
            if not in_nepal(lat, lon):
                continue
        return "File:" + p["pageimage"], f"Wikipedia: {title}"
    return None


def commons_candidate(place):
    """Fallback: a Commons file whose title names the place."""
    name = re.sub(r"\(.*?\)", " ", place["name"]).strip()
    kw = key_words(place["name"])
    data = http_json(COMMONS_API, {
        "action": "query", "format": "json", "list": "search",
        "srsearch": f'{name} Nepal filetype:bitmap', "srnamespace": 6, "srlimit": 10,
    })
    for hit in (data.get("query") or {}).get("search", []):
        title = hit.get("title", "")
        if re.search(r"\b(map|logo|flag|locator|diagram|stamp|coin)\b", title, re.I):
            continue
        if title_matches(kw, title.replace("File:", "")):
            return title, "Wikimedia Commons search"
    return None


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def file_info(file_title):
    """Licence, credit and sized URLs for a Commons file, or None if unusable."""
    data = http_json(COMMONS_API, {
        "action": "query", "format": "json", "titles": file_title,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime",
        "iiurlwidth": LARGE_W,
    })
    pages = (data.get("query") or {}).get("pages", {})
    for pid, p in pages.items():
        if pid == "-1" or not p.get("imageinfo"):
            return None  # not on Commons (e.g. local non-free file)
        ii = p["imageinfo"][0]
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            return None
        if (ii.get("width") or 0) < MIN_WIDTH:
            return None
        meta = ii.get("extmetadata", {})
        lic = strip_html(meta.get("LicenseShortName", {}).get("value"))
        if not lic or "fair use" in lic.lower() or "non-free" in lic.lower():
            return None
        large = ii.get("thumburl") or ii["url"]
        card = re.sub(r"/(\d+)px-", f"/{CARD_W}px-", large) if "/thumb/" in large else large
        return {
            "url": large,
            "card_url": card,
            "width": ii.get("thumbwidth") or ii.get("width"),
            "height": ii.get("thumbheight") or ii.get("height"),
            "file": file_title,
            "source_page": ii.get("descriptionurl"),
            "author": strip_html(meta.get("Artist", {}).get("value"))[:160] or "Unknown",
            "license": lic,
            "license_url": meta.get("LicenseUrl", {}).get("value"),
        }
    return None


def resolve(place):
    for finder in (wiki_candidate, commons_candidate):
        found = finder(place)
        if found:
            info = file_info(found[0])
            if info:
                info["matched_via"] = found[1]
                return info
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(DB_PATH)
    rows = con.execute("SELECT id, name, latitude, longitude FROM places ORDER BY id").fetchall()
    places = [{"id": str(r[0]), "name": r[1], "lat": r[2], "lon": r[3]} for r in rows]
    if args.limit:
        places = places[: args.limit]

    out = {}
    if os.path.exists(OUT_PATH) and not args.refresh:
        with open(OUT_PATH, encoding="utf-8") as fh:
            out = json.load(fh).get("places", {})
    todo = [p for p in places if p["id"] not in out]
    print(f"{len(places)} places, {len(todo)} to look up")

    def work(p):
        try:
            return p, resolve(p)
        except Exception as exc:
            print(f"  ! {p['id']} {p['name']}: {exc} (will retry next run)", file=sys.stderr)
            return p, LookupFailed

    done = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for p, info in pool.map(work, todo):
            if info is LookupFailed:
                continue
            out[p["id"]] = info  # None = looked up, nothing reliable found
            done += 1
            if done % 50 == 0:
                save(out)
                print(f"  {done}/{len(todo)}  matched so far: {sum(1 for v in out.values() if v)}")
    save(out)
    hits = sum(1 for v in out.values() if v)
    print(f"done: {hits}/{len(out)} places have a web image -> {OUT_PATH}")


def save(out):
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({
            "source": "Wikimedia Commons (free licences); see each entry for author and licence",
            "generated_by": "maintenance/fetch_web_images.py",
            "places": out,
        }, fh, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, OUT_PATH)


if __name__ == "__main__":
    main()
