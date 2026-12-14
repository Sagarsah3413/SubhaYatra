"""Fetch the articles in article_urls.txt and write candidate sentences for labelling.

Usage: python -m ml.collect_sentences [--urls FILE] [--out FILE]  (from client-server/)

Writes ml/candidates.csv (sentence, source_url). Labels are added by hand into
road_sentences.csv: blocked / one_way / resumed / irrelevant. Existing
road_sentences.csv rows are never overwritten."""

import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.conditions.sources import news  # noqa: E402
from app.conditions.sources.http import get  # noqa: E402

HERE = os.path.dirname(__file__)


def urls(path=os.path.join(HERE, "article_urls.txt")):
    with open(path, encoding="utf-8") as f:
        return [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--urls", default=os.path.join(HERE, "article_urls.txt"))
    ap.add_argument("--out", default=os.path.join(HERE, "candidates.csv"))
    args = ap.parse_args()
    todo = urls(args.urls)
    rows, failed = [], []
    for url in todo:
        try:
            art = news.article(get(url).text, url)
        except Exception as exc:  # one dead link must not stop the run
            failed.append((url, exc))
            continue
        rows += [(s, url) for s in art["sentences"]]
    out = args.out
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sentence", "source_url"])
        w.writerows(rows)
    print(f"{len(rows)} sentences from {len(todo) - len(failed)} articles -> {out}")
    for url, exc in failed:
        print("failed:", url, exc)


if __name__ == "__main__":
    main()
