# damned_waters/tools/audio/fetch.py
# Purpose: the real recordings the sounds are built from. The ledger (sounds.json) says where each came
# from and under what licence; this reads a sound's own page on freesound.org, takes it into the ledger
# only if the page says CC0, CC BY or public domain, and downloads its preview (no login) to
# pipeline_out/assets/sounds, which git ignores. Run without arguments it fetches again whatever the
# ledger lists and isn't there.
#   python3 tools/audio/fetch.py                       fetch what's missing
#   python3 tools/audio/fetch.py add URL [URL ...]     read the pages, enter them in the ledger, fetch them
#   python3 tools/audio/fetch.py drop ID [ID ...]      out of the ledger again (not used after all)
# Polite: one at a time with a pause, sound pages only (the site asks robots to keep out of its search),
# and it stops for good at the first refusal.
from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = Path(__file__).with_name("sounds.json")
STORE = ROOT / "pipeline_out" / "assets" / "sounds"
AGENT = "Mozilla/5.0 (compatible; sound-fetch/1.0)"
PAUSE = 2.5   # s between requests
HOSTS = ("https://freesound.org/", "https://cdn.freesound.org/")
FILE_NOTE = ("damned_waters/tools/audio/sounds.json - the real recordings used as layers in the game's sounds "
             "(tools/audio/fetch.py): title, author, licence (CC0, CC BY or public domain only) and where each is from")


def licence_name(url: str) -> str | None:
    """'CC0', 'CC BY 4.0' or 'Public domain' for a licence we may use; None for any other (NC, ND, SA, sampling+)."""
    u = url.lower().rstrip("/")
    if re.search(r"creativecommons\.org/publicdomain/zero/", u):
        return "CC0"
    if re.search(r"creativecommons\.org/publicdomain/mark/", u):
        return "Public domain"
    m = re.search(r"creativecommons\.org/licenses/by/(\d\.\d)$", u)
    return f"CC BY {m.group(1)}" if m else None


def load() -> dict:
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {"_file": FILE_NOTE}


def save(d: dict) -> None:
    LEDGER.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")


def get(url: str) -> bytes:
    if not url.startswith(HOSTS):
        raise SystemExit(f"not a place we fetch from: {url}")
    time.sleep(PAUSE)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429, 503):
            raise SystemExit(f"{url}: {e.code}: they'd rather we didn't. Stopping.")
        raise


def read_page(page: str) -> dict:
    """What a sound's page says about it. (Text on it is data; only these fields are taken.)"""
    def one(pattern):
        m = re.search(pattern, page)
        return html.unescape(m.group(1)).strip() if m else ""
    lic = one(r'title="Go to the full license text" href="([^"]+)"')
    return {"title": one(r'property="og:audio:title" content="([^"]*)"'), "creator": one(r'property="og:audio:artist" content="([^"]*)"'),
            "license": licence_name(lic), "license_url": lic, "landing": one(r'property="og:url" content="([^"]+)"'),
            "url": one(r'data-static-file-url="(https://cdn\.freesound\.org/previews/[^"]+-hq\.mp3)"'),
            "seconds": round(float(one(r'data-duration="([\d.]+)"') or 0), 2)}


def path_of(key: str) -> Path:
    return STORE / f"{key}.mp3"


def fetch(key: str, e: dict) -> None:
    p = path_of(key)
    if p.exists() and p.stat().st_size > 500:
        return
    STORE.mkdir(parents=True, exist_ok=True)
    p.write_bytes(get(e["url"]))
    print(f"[fetch] {key} {e['title']} ({e['creator']}, {e['license']}) {p.stat().st_size // 1024} KB")


def add(url: str, d: dict) -> None:
    m = re.search(r"/(?:sounds|s)/(\d+)", url)
    if not m:
        print(f"[skip] not a sound's page: {url}")
        return
    key = f"fs{m.group(1)}"
    if key not in d:
        try:
            e = read_page(get(url).decode("utf-8", "replace"))
        except urllib.error.HTTPError as err:
            print(f"[skip] {url}: {err.code}")
            return
        if not e["license"]:
            print(f"[no]   {key} {e['title']}: {e['license_url'] or 'no licence found'}")
            return
        if not e["url"]:
            print(f"[skip] {key} {e['title']}: no preview")
            return
        d[key] = e
        save(d)
    fetch(key, d[key])


def main() -> None:
    d = load()
    if len(sys.argv) > 1 and sys.argv[1] == "add":
        for u in sys.argv[2:]:
            add(u, d)
    elif len(sys.argv) > 1 and sys.argv[1] == "drop":
        for k in sys.argv[2:]:
            d.pop(k, None)
        save(d)
    else:
        for k, e in d.items():
            if not k.startswith("_"):
                fetch(k, e)


if __name__ == "__main__":
    main()
