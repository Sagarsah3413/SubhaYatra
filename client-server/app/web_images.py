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
    return _public(rec)


def _public(rec):
    out = {k: rec.get(k) for k in _PUBLIC_FIELDS}
    out["url"] = _snap_thumb(out["url"])
    out["card_url"] = _snap_thumb(out["card_url"])
    return out


def all_credits():
    """List of (place_id, record) for every mapped place, for a credits page."""
    return [(pid, _public(rec)) for pid, rec in _mapping().items() if rec]
