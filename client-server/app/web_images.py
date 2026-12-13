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
from functools import lru_cache

_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "datasets", "derived", "place_images_web.json",
)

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
    return {k: rec.get(k) for k in _PUBLIC_FIELDS}


def all_credits():
    """List of (place_id, record) for every mapped place, for a credits page."""
    return [(pid, {k: rec.get(k) for k in _PUBLIC_FIELDS})
            for pid, rec in _mapping().items() if rec]
