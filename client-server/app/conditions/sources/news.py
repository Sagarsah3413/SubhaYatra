"""Road-update news: Kathmandu Post (national) and The Himalayan Times (nepal).

Listing pages give article links; only road-topic links are kept. Each article
is reduced to its title, publish time and body sentences."""

import re
from datetime import datetime, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .http import get, to_utc_naive

LISTINGS = (
    ("https://kathmandupost.com/national", "https://kathmandupost.com", "/national/20"),
    ("https://thehimalayantimes.com/nepal", "https://thehimalayantimes.com", "/nepal/"),
)
SITES = {"ktp": LISTINGS[0], "ht": LISTINGS[1]}


class SourceError(RuntimeError):
    """The site is reachable but unusable: its listing changed, or no article could be read."""
ROAD_TOPIC = re.compile(r"highway|road|landslide|blocked|obstruct|traffic", re.I)
BOILERPLATE = re.compile(r"^(subscribe|share|more|read more|also read|published at|follow us|©|key takeaways)", re.I)
MAX_ARTICLES = 8
NPT = timedelta(hours=5, minutes=45)


def article_links(html, base, road_only=True):
    soup = BeautifulSoup(html, "html.parser")
    prefix = next((p for _, b, p in LISTINGS if b == base), "/")
    seen, out = set(), []
    for a in soup.find_all("a", href=True):
        url = urljoin(base + "/", a["href"]).split("#")[0].split("?")[0]
        path = url[len(base):] if url.startswith(base) else None
        if not path or not path.startswith(prefix) or (road_only and not ROAD_TOPIC.search(path)):
            continue
        if url not in seen:
            seen.add(url)
            out.append(url)
    return out


def _parse_time(value):
    """ISO-ish timestamp -> naive UTC. Zone-less values from these sites are Nepal time."""
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return to_utc_naive(dt) if dt.tzinfo else dt - NPT


def _published(soup, html, url):
    candidates = []
    for attrs in ({"itemprop": "datePublished"}, {"property": "article:published_time"}):
        tag = soup.find("meta", attrs=attrs)
        if tag and tag.get("content"):
            candidates.append(tag["content"])
    candidates += re.findall(r'"datePublished"\s*:\s*"([^"]+)"', html)
    # A value with an explicit zone beats a zone-less one.
    candidates.sort(key=lambda v: 0 if re.search(r"(Z|[+-]\d\d:?\d\d)$", v.strip()) else 1)
    for value in candidates:
        parsed = _parse_time(value)
        if parsed:
            return parsed
    m = re.search(r"/(20\d\d)/(\d\d)/(\d\d)/", url)
    if m:  # URL gives only the day: use noon Nepal time so the UTC date matches
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), 12) - NPT
    return datetime.utcnow()


def _sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'])", text)
    return [p.strip() for p in parts if len(p.strip()) >= 25 and not BOILERPLATE.match(p.strip())]


def article(html, url):
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.find("meta", property="og:title") or {}).get("content") or ""
    sentences = []
    for p in soup.find_all("p"):
        text = p.get_text(" ", strip=True)
        if BOILERPLATE.match(text):
            continue
        sentences += _sentences(text)
    return {"url": url, "title": title, "published_at": _published(soup, html, url),
            "sentences": list(dict.fromkeys(sentences))}


def fetch(site, max_articles=MAX_ARTICLES):
    """Fetch recent road articles from one site ("ktp" or "ht").

    A broken article is skipped. Raises if the listing is unreachable, if it has no article
    links at all (the page layout changed), or if every road article failed. A day with no
    road stories returns []."""
    listing, base, _ = SITES[site]
    html = get(listing).text
    if not article_links(html, base, road_only=False):
        raise SourceError(f"{site}: listing has no article links; the page layout may have changed")
    links = article_links(html, base)[:max_articles]
    out, errors = [], []
    for url in links:
        try:
            out.append(article(get(url).text, url))
        except Exception as exc:  # one bad article must not lose the rest
            errors.append(f"{url}: {type(exc).__name__}: {exc}")
    if links and not out:
        raise SourceError(f"{site}: every article failed; first error: {errors[0]}")
    return out
