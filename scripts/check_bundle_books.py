#!/usr/bin/env python3
"""Check that every book the theme links to still exists in the store.

Bundle pages look books up by product handle. If a product is renamed,
deleted or unpublished, the bundle can't be bought. This script finds every
product handle in the theme and asks the live store whether it exists.

Usage:
    python3 scripts/check_bundle_books.py [--store https://psy-cho.com]

Exit code 1 if a bundle page (a file with a one-click bundle checkout)
links to a missing book, so a scheduled GitHub run fails and GitHub emails
you. Missing handles in other files are listed as warnings only, since some
pages try a second handle when the first is missing.
"""
import argparse
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIRS = ["snippets", "templates", "layout", "sections"]
HANDLE_PATTERNS = [
    re.compile(r"all_products\[\s*'([^']+)'\s*\]"),
    re.compile(r'all_products\[\s*"([^"]+)"\s*\]'),
    re.compile(r"\bhandle\d+:\s*'([^']+)'"),  # bundle-landing parameters
]
BUNDLE_MARKERS = ("render 'bundle-landing'", "/cart/add.js")


def find_handles():
    """Return {file: [handles]} and the set of files that sell bundles."""
    found, bundles = {}, set()
    for d in THEME_DIRS:
        for path in sorted((ROOT / d).glob("*.liquid")):
            text = path.read_text(encoding="utf-8")
            handles = []
            for pat in HANDLE_PATTERNS:
                handles += [h for h in pat.findall(text) if "{{" not in h]
            if handles:
                rel = str(path.relative_to(ROOT))
                found[rel] = list(dict.fromkeys(handles))
                if any(m in text for m in BUNDLE_MARKERS):
                    bundles.add(rel)
    return found, bundles


def product_exists(store, handle, retries=3):
    url = f"{store.rstrip('/')}/products/{handle}.js"
    req = urllib.request.Request(url, headers={"User-Agent": "theme-bundle-check"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status == 200
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False
            if e.code == 429 or e.code >= 500:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Could not reach {url}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store", default=os.environ.get("STORE_URL", "https://psy-cho.com"))
    args = ap.parse_args()

    found, bundles = find_handles()
    unique = sorted({h for hs in found.values() for h in hs})
    print(f"Checking {len(unique)} product handles from {len(found)} theme files against {args.store}\n")

    missing = set()
    for h in unique:
        if not product_exists(args.store, h):
            missing.add(h)
        time.sleep(0.2)

    broken_bundles, warnings = {}, {}
    for f, hs in found.items():
        gone = [h for h in hs if h in missing]
        if gone:
            (broken_bundles if f in bundles else warnings)[f] = gone

    for title, group in (("BUNDLES WITH MISSING BOOKS", broken_bundles),
                         ("Other files with missing handles (may be intentional fallbacks)", warnings)):
        if group:
            print(title)
            for f, gone in group.items():
                print(f"  {f}")
                for h in gone:
                    print(f"    - {h}")
            print()

    if not missing:
        print("All books found.")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            if broken_bundles:
                out.write("## Bundles with missing books\n\n")
                for f, gone in broken_bundles.items():
                    out.write(f"- `{f}`: " + ", ".join(f"`{h}`" for h in gone) + "\n")
            else:
                out.write("All bundle books found.\n")

    sys.exit(1 if broken_bundles else 0)


if __name__ == "__main__":
    main()
