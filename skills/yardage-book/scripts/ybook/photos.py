"""Free photos of a course for the cover, from Wikimedia Commons. Everything there may be
printed, as long as the photographer and the license are named, which the cover does."""
import json
import os
import re

from . import net

API = "https://commons.wikimedia.org/w/api.php"


def _ask(params):
    data = net.get(API, {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|extmetadata",
                         "iiurlwidth": 2400, "iiextmetadatafilter": "LicenseShortName|Artist|ImageDescription", **params}, tries=3)
    return json.loads(data).get("query", {}).get("pages", {}).values()


def _plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def find(name, more=""):
    """Photos whose title or category names the course. Big landscape pictures first."""
    seen, out = set(), []
    words = set(re.findall(r"\w+", name.lower())) - {"golf", "club", "course", "links", "the", "at", "of"}
    try:
        found = json.loads(net.get(API, {"action": "query", "format": "json", "list": "search", "srnamespace": 14, "srlimit": 10, "srsearch": name}, tries=3))
        cats = [r["title"] for r in found["query"]["search"] if words and words <= set(re.findall(r"\w+", r["title"].lower()))][:3]
    except (RuntimeError, KeyError, ValueError):
        cats = []
    asks = [{"generator": "categorymembers", "gcmtype": "file", "gcmlimit": 80, "gcmtitle": c} for c in cats or [f"Category:{name}"]]
    asks.append({"generator": "search", "gsrnamespace": 6, "gsrlimit": 40, "gsrsearch": f"{name} {more}".strip()})
    for params in asks:
        try:
            pages = _ask(params)
        except RuntimeError as e:
            net.say(f"Commons: {e}")
            continue
        for p in pages:
            if p["title"] in seen or "imageinfo" not in p:
                continue
            seen.add(p["title"])
            i, m = p["imageinfo"][0], p["imageinfo"][0].get("extmetadata", {})
            if not p["title"].lower().endswith((".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp")):
                continue
            out.append({"file": p["title"], "w": i["width"], "h": i["height"], "license": _plain(m.get("LicenseShortName", {}).get("value")),
                        "by": _plain(m.get("Artist", {}).get("value"))[:60], "about": _plain(m.get("ImageDescription", {}).get("value"))[:120],
                        "look": i.get("thumburl") or i["url"], "page": i.get("descriptionurl", "")})
    out.sort(key=lambda r: (r["w"] < 1600, r["w"] < r["h"], -r["w"]))
    return out


def take(folder, title):
    """Downloads one photo into the work folder and writes it and its credit into book.json."""
    title = title if title.startswith("File:") else "File:" + title
    pages = list(_ask({"titles": title}))
    if not pages or "imageinfo" not in pages[0]:
        raise SystemExit(f"Commons has no file called {title}.")
    i = pages[0]["imageinfo"][0]
    m = i.get("extmetadata", {})
    by = _plain(m.get("Artist", {}).get("value")) or "unknown"
    lic = _plain(m.get("LicenseShortName", {}).get("value")) or "see Commons"
    raw = net.get(i.get("thumburl") or i["url"], timeout=120)
    ext = ".png" if (i.get("thumburl") or i["url"]).lower().endswith(".png") else ".jpg"
    path = os.path.join(folder, "cover-photo" + ext)
    with open(path, "wb") as f:
        f.write(raw)
    book_path = os.path.join(folder, "book.json")
    with open(book_path, encoding="utf-8") as f:
        book = json.load(f)
    cover = book.setdefault("cover", {})
    cover["photo"] = os.path.basename(path)
    cover["credit"] = f"Photo: {by[:50]}, {lic}, Wikimedia Commons"
    with open(book_path, "w", encoding="utf-8") as f:
        json.dump(book, f, ensure_ascii=False, indent=2)
    return path, cover["credit"]
