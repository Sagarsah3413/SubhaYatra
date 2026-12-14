"""Polite HTTP: identifying User-Agent, 15 s timeout, at most 1 request/second per host."""

import threading
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

USER_AGENT = "SubhaYatraBot/1.0 (portfolio project)"
MIN_INTERVAL_S = 1.0
_last = {}
_lock = threading.Lock()


def get(url, *, params=None, timeout=15):
    host = urlparse(url).netloc
    with _lock:
        wait = MIN_INTERVAL_S - (time.monotonic() - _last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.monotonic()
    resp = requests.get(url, params=params, timeout=timeout, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    return resp


def to_utc_naive(value):
    """Aware datetime or ISO string -> naive UTC datetime."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value
