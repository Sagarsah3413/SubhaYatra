"""
High-resolution, freely licensed photos mapped to places.

The mapping lives in `datasets/derived/place_images_web.json`, produced by
`maintenance/fetch_web_images.py` from Wikimedia Commons. Each entry carries the
image URLs plus the author, licence and source page needed for attribution.

Places without a reliable match have no entry (or a null one) and keep their
bundled dataset photos.
"""

import json
import os
import re
from functools import lru_cache

_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "datasets", "derived", "place_images_web.json",
)

# Wikimedia only serves thumbnails at standard widths; any other width returns
# HTTP 400 ("Use thumbnail sizes list"). Snap stored URLs to the nearest step.
_THUMB_STEPS = (120, 250, 330, 500, 960, 1280, 1920)
_THUMB_RE = re.compile(r"/(\d+)px-")


def _snap_thumb(url):
    if not url or "/thumb/" not in url:
        return url
    m = _THUMB_RE.search(url)
    if not m:
        return url
    width = int(m.group(1))
    step = min((s for s in _THUMB_STEPS if s >= width), default=_THUMB_STEPS[-1])
    return _THUMB_RE.sub(f"/{step}px-", url, count=1)


# Local WebP copies written by maintenance/fetch_web_images.py (git-ignored).
LOCAL_DIR = os.path.join(os.path.dirname(_PATH), os.pardir, "web_images")

_PUBLIC_FIELDS = ("url", "card_url", "width", "height", "author", "license", "license_url", "source_page")


@lru_cache(maxsize=1)
def _load(mtime):
    try:
        with open(_PATH, encoding="utf-8") as fh:
            return json.load(fh).get("places", {})
    except (OSError, ValueError):
        return {}


def _mapping():
    try:
        mtime = os.path.getmtime(_PATH)
    except OSError:
        return {}
    return _load(mtime)  # re-reads automatically when the file is regenerated


def get(place_id):
    """Public attribution-ready image record for a place id, or None."""
    rec = _mapping().get(str(place_id))
    if not rec:
        return None
    return _public(str(place_id), rec)


def _has_local(pid):
    return (os.path.exists(os.path.join(LOCAL_DIR, f"{pid}-l.webp"))
            and os.path.exists(os.path.join(LOCAL_DIR, f"{pid}-c.webp")))


def _public(pid, rec):
    out = {k: rec.get(k) for k in _PUBLIC_FIELDS}
    if _has_local(pid):
        # Downloaded once by maintenance/fetch_web_images.py: same-origin, long-cached WebP.
        out["url"] = f"/api/images/web/{pid}-l.webp"
        out["card_url"] = f"/api/images/web/{pid}-c.webp"
    else:
        # Not downloaded yet: fall back to Wikimedia at standard widths.
        remote = rec.get("remote_url") or rec.get("url")
        out["url"] = _snap_thumb(remote)
        out["card_url"] = _snap_thumb(re.sub(r"/\d+px-", "/500px-", remote or "", count=1)) if remote else None
    return out


def all_credits():
    """List of (place_id, record) for every mapped place, for a credits page."""
    return [(pid, _public(pid, rec)) for pid, rec in _mapping().items() if rec]
