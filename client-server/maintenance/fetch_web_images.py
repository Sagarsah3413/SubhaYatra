"""
Map places in tourism.db to high-resolution, freely licensed Wikimedia Commons
photos, then download each photo ONCE and store resized WebP copies locally so
the site never hotlinks Wikimedia at runtime.

Outputs
  datasets/derived/place_images_web.json   mapping + author/licence/source (committed)
  datasets/web_images/<id>-l.webp          1280px gallery image (git-ignored, generated)
  datasets/web_images/<id>-c.webp          640px card image      (git-ignored, generated)

Pipeline (batched to stay well inside Wikimedia's rate limits)
  1. Title lookup: up to 25 places (2 title spellings each) per Wikipedia API
     request, following redirects. ~45 requests for 1,057 places.
  2. Search (optional, --search): one request per still-unmatched place, paced.
     Slow by nature, so it is opt-in and capped with --max-search.
  3. Licence/size info: 50 Commons files per request.
  4. Download: one 1280px thumbnail per matched image, resized locally to WebP.

Relevance rules (a wrong photo is worse than no photo)
  - The article/file title must contain the place's distinctive words.
  - When both sides have coordinates, the article must lie within MAX_KM of the
    place and inside Nepal. "List of ..." pages are rejected.
  - Free licence only, original at least MIN_WIDTH px wide.

Usage (from client-server/)
  .venv/Scripts/python.exe maintenance/fetch_web_images.py                 # batched lookup + download
  .venv/Scripts/python.exe maintenance/fetch_web_images.py --search --max-search 150
  .venv/Scripts/python.exe maintenance/fetch_web_images.py --download-only # re-create local files
  .venv/Scripts/python.exe maintenance/fetch_web_images.py --refresh       # forget previous results

Network: en.wikipedia.org, commons.wikimedia.org, upload.wikimedia.org only.
"""

import argparse
import io
import json
import math
import os
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB_PATH = os.path.join(ROOT, "tourism.db")
OUT_PATH = os.path.join(ROOT, "datasets", "derived", "place_images_web.json")
IMG_DIR = os.path.join(ROOT, "datasets", "web_images")

UA = "SubhaYatraImageMapper/2.0 (open-source Nepal travel planner)"
WIKI_API = "https://en.wikipedia.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

MAX_KM = 40
MIN_WIDTH = 1000
SOURCE_W = 1280          # Wikimedia standard thumbnail width (others return HTTP 400)
LARGE_W, CARD_W = 1280, 640
TITLE_BATCH = 25         # places per title-lookup request (2 spellings each = 50 titles)
INFO_BATCH = 50          # files per imageinfo request (API maximum)
API_GAP = 1.0            # seconds between API requests
DOWNLOAD_GAP = 0.5       # seconds between image downloads

NEPAL_BOX = (26.2, 30.6, 79.9, 88.3)
STOPWORDS = {
    "the", "of", "and", "in", "at", "a", "to", "nepal", "temple", "mandir",
    "lake", "tal", "park", "national", "village", "villages", "viewpoint",
    "viewpoints", "local", "area", "region", "trek", "trekking", "hill",
    "hills", "river", "waterfall", "falls", "micro", "conservation",
    "museum", "gumba", "monastery", "stupa", "durbar", "square", "bazaar",
    "homestay", "homestays", "danda", "khola", "base", "camp", "pokhari",
}


# ── HTTP ──────────────────────────────────────────────────────────────────────

class LookupFailed(Exception):
    """Network failure: retry on the next run instead of caching 'no image'."""


def _get(url, gap, retries=5):
    for attempt in range(retries):
        time.sleep(gap)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503):
                wait = int(exc.headers.get("Retry-After") or 0) or 10 * 2 ** attempt
                print(f"  ~ HTTP {exc.code}, waiting {wait}s", file=sys.stderr)
                time.sleep(min(wait, 120))
                continue
            raise LookupFailed(f"HTTP {exc.code} for {url[:100]}")
        except Exception as exc:
            print(f"  ~ {exc}, retrying", file=sys.stderr)
            time.sleep(5 * 2 ** attempt)
    raise LookupFailed(url[:100])


def api(base, params):
    params = {"format": "json", "formatversion": "2", "maxlag": "5", **params}
    return json.loads(_get(base + "?" + urllib.parse.urlencode(params), API_GAP))


# ── Matching helpers ──────────────────────────────────────────────────────────

def words(text):
    plain = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", plain.lower())


def key_words(name):
    main = re.sub(r"\(.*?\)", " ", name or "")
    kw = [w for w in words(main) if w not in STOPWORDS and len(w) > 2]
    return kw or [w for w in words(main) if len(w) > 2]


def title_matches(kw, title):
    tw = set(words(title))
    return bool(kw) and all(w in tw for w in kw)


def km(a_lat, a_lon, b_lat, b_lon):
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lon - a_lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def in_nepal(lat, lon):
    return NEPAL_BOX[0] <= lat <= NEPAL_BOX[1] and NEPAL_BOX[2] <= lon <= NEPAL_BOX[3]


def article_ok(place, page):
    """Accept a Wikipedia page as this place's article."""
    title = page.get("title", "")
    if page.get("missing") or not page.get("pageimage"):
        return False
    if title.lower().startswith(("list of", "lists of")):
        return False
    if not title_matches(key_words(place["name"]), title):
        return False
    coords = (page.get("coordinates") or [{}])[0]
    lat, lon = coords.get("lat"), coords.get("lon")
    if lat is not None:
        if not in_nepal(lat, lon):
            return False
        if place["lat"] is not None and km(place["lat"], place["lon"], lat, lon) > MAX_KM:
            return False
    return True


def title_variants(name):
    main = re.sub(r"\(.*?\)", " ", name or "").strip()
    main = re.sub(r"\s+", " ", main)
    if not main:
        return []
    first_cap = main[0].upper() + main[1:]
    title_case = " ".join(w[:1].upper() + w[1:] for w in main.split(" "))
    return list(dict.fromkeys([first_cap, title_case]))


# ── Phase 1: batched exact-title lookup ───────────────────────────────────────

def phase_titles(places):
    found = {}
    for i in range(0, len(places), TITLE_BATCH):
        chunk = places[i:i + TITLE_BATCH]
        wanted = {}  # requested title -> [places]
        for p in chunk:
            for t in title_variants(p["name"]):
                wanted.setdefault(t, []).append(p)
        data = api(WIKI_API, {
            "action": "query", "titles": "|".join(wanted), "redirects": "1",
            "prop": "pageimages|coordinates", "piprop": "name", "pilicense": "free",
            "colimit": "max",
        })
        q = data.get("query", {})
        # Follow normalisation and redirects back to the requested title.
        alias = {}
        for step in ("normalized", "redirects"):
            for m in q.get(step, []):
                alias[m["to"]] = alias.get(m["from"], m["from"])
        for page in q.get("pages", []):
            requested = alias.get(page.get("title"), page.get("title"))
            # A redirect chain can pass through a normalised title too.
            requested = alias.get(requested, requested)
            for p in wanted.get(requested, []):
                if p["id"] not in found and article_ok(p, page):
                    found[p["id"]] = ("File:" + page["pageimage"], f"Wikipedia: {page['title']}")
        print(f"  titles {min(i + TITLE_BATCH, len(places))}/{len(places)}: {len(found)} matched")
    return found


# ── Phase 2: per-place search (opt-in) ────────────────────────────────────────

def phase_search(places):
    found = {}
    for n, p in enumerate(places, 1):
        name = re.sub(r"\(.*?\)", " ", p["name"]).strip()
        data = api(WIKI_API, {
            "action": "query", "generator": "search", "gsrsearch": f"{name} Nepal",
            "gsrlimit": "5", "prop": "pageimages|coordinates", "piprop": "name",
            "pilicense": "free", "colimit": "max",
        })
        pages = sorted(data.get("query", {}).get("pages", []), key=lambda pg: pg.get("index", 99))
        for page in pages:
            if article_ok(p, page):
                found[p["id"]] = ("File:" + page["pageimage"], f"Wikipedia: {page['title']}")
                break
        if n % 25 == 0:
            print(f"  search {n}/{len(places)}: {len(found)} matched")
    return found


# ── Phase 3: batched licence + size info ──────────────────────────────────────

def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


_MAP_RE = re.compile(r"(?<![a-z])map|map(?![a-z])|locator", re.I)


def is_map(file_title, categories):
    """True for maps: the file name or a Commons category says so (e.g. 'Maps of Namkha')."""
    if _MAP_RE.search(file_title):
        return True
    return any(c.strip().lower().startswith(("maps of", "locator maps", "location maps"))
               or c.strip().lower().endswith(" maps")
               for c in (categories or "").split("|"))


def phase_info(file_titles):
    info = {}
    titles = sorted(set(file_titles))
    for i in range(0, len(titles), INFO_BATCH):
        data = api(COMMONS_API, {
            "action": "query", "titles": "|".join(titles[i:i + INFO_BATCH]),
            "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime",
            "iiurlwidth": str(SOURCE_W),
        })
        q = data.get("query", {})
        norm = {m["to"]: m["from"] for m in q.get("normalized", [])}
        for page in q.get("pages", []):
            ii = (page.get("imageinfo") or [None])[0]
            if page.get("missing") or not ii:
                continue  # not on Commons (e.g. a local non-free file)
            if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
                continue
            if (ii.get("width") or 0) < MIN_WIDTH:
                continue
            meta = ii.get("extmetadata", {})
            lic = strip_html(meta.get("LicenseShortName", {}).get("value"))
            if not lic or "fair use" in lic.lower() or "non-free" in lic.lower():
                continue
            title = page["title"]
            if is_map(title, strip_html(meta.get("Categories", {}).get("value"))):
                continue  # an administrative or locator map, not a photo of the place
            info[norm.get(title, title)] = info[title] = {
                "remote_url": ii.get("thumburl") or ii["url"],
                "file": title,
                "source_page": ii.get("descriptionurl"),
                "author": strip_html(meta.get("Artist", {}).get("value"))[:160] or "Unknown",
                "license": lic,
                "license_url": meta.get("LicenseUrl", {}).get("value"),
            }
    return info


# ── Phase 4: download once, store resized WebP ────────────────────────────────

def local_paths(pid):
    return os.path.join(IMG_DIR, f"{pid}-l.webp"), os.path.join(IMG_DIR, f"{pid}-c.webp")


def download(pid, rec):
    from PIL import Image  # Pillow, already in the backend venv

    large, card = local_paths(pid)
    if os.path.exists(large) and os.path.exists(card):
        return True
    raw = _get(rec["remote_url"], DOWNLOAD_GAP)
    with Image.open(io.BytesIO(raw)) as im:
        im = im.convert("RGB")
        os.makedirs(IMG_DIR, exist_ok=True)
        for path, width, quality in ((large, LARGE_W, 80), (card, CARD_W, 76)):
            copy = im.copy()
            if copy.width > width:
                copy = copy.resize((width, round(copy.height * width / copy.width)), Image.LANCZOS)
            copy.save(path, "WEBP", quality=quality, method=5)
            if path == large:
                rec["width"], rec["height"] = copy.width, copy.height
    return True


# ── Driver ────────────────────────────────────────────────────────────────────

def load_out():
    """(places mapping, set of place ids already tried by exact title)."""
    if os.path.exists(OUT_PATH):
        with open(OUT_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        return data.get("places", {}), set(data.get("title_tried", []))
    return {}, set()


def save(out, tried):
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({
            "source": "Wikimedia Commons (free licences); see each entry for author and licence",
            "generated_by": "maintenance/fetch_web_images.py",
            "title_tried": sorted(tried, key=int),
            "places": out,
        }, fh, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, OUT_PATH)


def upgrade_legacy(rec):
    """Entries from the v1 script stored sized remote URLs instead of remote_url."""
    if rec and "remote_url" not in rec:
        rec["remote_url"] = re.sub(r"/\d+px-", f"/{SOURCE_W}px-", rec.get("url") or "")
        for k in ("url", "card_url", "matched_via_v1"):
            rec.pop(k, None)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--refresh", action="store_true", help="forget previous lookups")
    ap.add_argument("--search", action="store_true", help="also run the slow per-place search")
    ap.add_argument("--max-search", type=int, default=100)
    ap.add_argument("--download-only", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(DB_PATH)
    rows = con.execute("SELECT id, name, latitude, longitude FROM places ORDER BY id").fetchall()
    places = [{"id": str(r[0]), "name": r[1], "lat": r[2], "lon": r[3]} for r in rows]
    if args.limit:
        places = places[: args.limit]

    if args.refresh:
        out, tried = {}, set()
    else:
        loaded, tried = load_out()
        out = {k: upgrade_legacy(v) for k, v in loaded.items()}
    t0 = time.time()

    if not args.download_only:
        # Title lookup for places never tried by title (tracked separately from search).
        todo = [p for p in places if not out.get(p["id"]) and p["id"] not in tried]
        print(f"phase 1: title lookup for {len(todo)} places")
        hits = phase_titles(todo)

        searched = {}
        if args.search:
            rest = [p for p in places if not out.get(p["id"]) and p["id"] not in hits
                    and out.get(p["id"], "untried") == "untried"][: args.max_search]
            print(f"phase 2: search for {len(rest)} places")
            searched = phase_search(rest)
            for p in rest:
                if p["id"] not in searched:
                    out[p["id"]] = None  # searched, nothing reliable: skip next time
        hits.update(searched)

        print(f"phase 3: licence info for {len(hits)} files")
        info = phase_info(f for f, _ in hits.values())
        for pid, (file_title, via) in hits.items():
            rec = info.get(file_title)
            if rec:
                out[pid] = {**rec, "matched_via": via}
        tried.update(p["id"] for p in todo)
        save(out, tried)

    entries = [(pid, rec) for pid, rec in out.items() if rec]
    print(f"phase 4: download {len(entries)} images (existing files are skipped)")
    failed = 0
    for n, (pid, rec) in enumerate(entries, 1):
        try:
            download(pid, rec)
        except Exception as exc:
            failed += 1
            print(f"  ! {pid}: {exc}", file=sys.stderr)
        if n % 25 == 0:
            save(out, tried)
            print(f"  downloaded {n}/{len(entries)}")
    save(out, tried)
    print(f"done in {time.time() - t0:.0f}s: {len(entries)} mapped, {failed} downloads failed")


if __name__ == "__main__":
    main()
