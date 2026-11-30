import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://images-api.nasa.gov/search"


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def _get_json(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def fetch_nasa_image(query, cache_dir: Path, pick=0):
    """Search the NASA Image Library, download one image and cache it."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / f"{_slug(query)}-{pick}.jpg"
    if target.exists():
        return target

    params = urllib.parse.urlencode({"q": query, "media_type": "image"})
    items = _get_json(f"{API}?{params}")["collection"]["items"]
    if not items:
        return None
    item = items[min(pick, len(items) - 1)]

    files = [f for f in _get_json(item["href"]) if f.lower().endswith(".jpg")]
    chosen = None
    for suffix in ("~large.jpg", "~medium.jpg", "~orig.jpg"):
        chosen = next((f for f in files if f.endswith(suffix)), None)
        if chosen:
            break
    chosen = (chosen or files[0]).replace("http://", "https://")
    urllib.request.urlretrieve(urllib.parse.quote(chosen, safe=":/~"), target)

    # Keep track of where the image comes from (credits)
    info = item["data"][0]
    target.with_suffix(".txt").write_text(
        f"NASA ID: {info.get('nasa_id')}\nTitle: {info.get('title')}\nCenter: {info.get('center')}\n",
        encoding="utf-8",
    )
    return target