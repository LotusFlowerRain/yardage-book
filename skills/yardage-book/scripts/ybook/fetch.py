"""Collects everything a book needs about one course and keeps it in a folder:
holes and shapes, an aerial photo, heights, and the weather."""
import io
import json
import math
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import osm
from .geo import Plane, along, box, dist, inside, left_of, path_length, to_line, to_ring, unit
from .net import get, say

Image.MAX_IMAGE_PIXELS = None
HEIGHTS = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer"
PHOTOS = "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage"
PHOTOS_2 = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export"
TILES = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"


class Grid:
    """A picture or a table of heights with its place on the Web Mercator map."""

    def __init__(self, data, west, north, px):
        self.data, self.west, self.north, self.px = data, west, north, px

    def at(self, mx, my):
        """Values between the pixels, for arrays of Mercator positions."""
        a = self.data
        h, w = a.shape[:2]
        c = np.clip((np.asarray(mx) - self.west) / self.px - 0.5, 0, w - 1.001)
        r = np.clip((self.north - np.asarray(my)) / self.px - 0.5, 0, h - 1.001)
        c0, r0 = c.astype(int), r.astype(int)
        fc, fr = c - c0, r - r0
        if a.ndim == 3:
            fc, fr = fc[..., None], fr[..., None]
        top = a[r0, c0] * (1 - fc) + a[r0, c0 + 1] * fc
        low = a[r0 + 1, c0] * (1 - fc) + a[r0 + 1, c0 + 1] * fc
        return top * (1 - fr) + low * fr


def mercator(plane, x, y):
    """Mercator positions for arrays of positions on the plane."""
    lon = plane.lon + np.asarray(x) / plane.kx
    lat = np.radians(plane.lat + np.asarray(y) / plane.ky)
    return 6378137.0 * np.radians(lon), 6378137.0 * np.log(np.tan(np.pi / 4 + lat / 2))


def in_usa(lon, lat):
    """Roughly the area that the free photos and laser heights of the USGS cover."""
    return ((-125.5 < lon < -66.5 and 24.3 < lat < 49.6) or (-170 < lon < -129 and 51 < lat < 71.5)
            or (-160.6 < lon < -154.5 and 18.7 < lat < 22.4) or (-67.5 < lon < -64.4 and 17.5 < lat < 18.7))


def course(course_id, folder, name=None, patch=None, aerial=True, units=None):
    os.makedirs(folder, exist_ok=True)
    say("Map of the course from OpenStreetMap ...")
    elements = osm.download(course_id)
    lines = [p for e in elements[:1] for r in osm.raw_lines(e) for p in r] or [(elements[0]["lon"], elements[0]["lat"])]
    b = box(lines)
    plane = Plane((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    shapes = osm.shapes_of(elements, plane)
    found, outlines = osm.courses_in(elements, plane, shapes)
    patch = patch or {}
    chosen = choose(found, course_id, name, elements[0].get("tags", {}).get("name", "")) if found or not patch.get("holes") else {
        "name": elements[0].get("tags", {}).get("name", "Golf course"), "holes": {}, "guessed": [], "total": 18}
    notes = []
    if len(found) > 1:
        others = ", ".join(f"{s['name']} ({len(s['holes'])} holes)" for s in found if s is not chosen)
        notes.append(f"This is {chosen['name']}. The map also has: {others}. Use --course NAME to switch.")
    if chosen["guessed"]:
        notes.append(f"These hole numbers are a guess, compare them with the scorecard: {chosen['guessed']}.")
    greens = [s["pts"] for s in shapes if s["kind"] == "green"]
    tees = [s["pts"] for s in shapes if s["kind"] == "tee"]
    holes = {}
    for n, h in chosen["holes"].items():
        holes[n] = {"n": n, "par": h.par, "hcp": h.hcp, "line": h.line}
    for n, p in (patch.get("holes") or {}).items():
        spot = holes.setdefault(int(n), {"n": int(n), "par": None, "hcp": None})
        if p.get("line"):
            spot["line"] = [plane.xy(lon, lat) for lat, lon in p["line"]]
        if p.get("green"):
            greens.append([plane.xy(lon, lat) for lat, lon in p["green"]])
            shapes.append({"kind": "green", "pts": greens[-1]})
    for n, h in holes.items():
        if not h.get("line"):
            raise SystemExit(f"Hole {n} in the patch needs a line: tee, corners and green as [lat, lon].")
        ring, mid = osm.green_for(h["line"], greens)
        if ring is None:
            notes.append(f"Hole {n}: the green is not on the map, so the book draws a circle and shows no slopes.")
            ring = [(mid[0] + 13 * math.cos(a / 12 * math.pi), mid[1] + 13 * math.sin(a / 12 * math.pi)) for a in range(24)]
        h["green"], h["mid"], h["drawn"] = ring, mid, ring in greens
    # Forward tees can sit far beside the line of the hole, so each tee goes to the hole that starts closest to it.
    starts = {("this", n): start_of(h["line"]) for n, h in holes.items()}
    starts.update({(s["name"], n): start_of(h.line) for s in found if s is not chosen for n, h in s["holes"].items()})
    for h in holes.values():
        h["tees"] = []
    for t in tees:
        c = centre(t)
        far, key = min((to_line(c, line)[0], k) for k, line in starts.items())
        if far < 90 and key[0] == "this":
            holes[key[1]]["tees"].append(t)
    # The last holes can be missing too, so this counts to the end of the course and not to the last hole it found.
    missing = [n for n in range(1, osm.total_of({"holes": holes}) + 1) if n not in holes] if holes else []
    if missing or not holes:
        notes.append(f"Not on the map: holes {missing or 'all'}. Add them with a patch file, see references/data-sources.md.")
    if not holes:
        raise SystemExit("\n".join(notes))
    # Keep what is close to the holes, a course can sit in the middle of a town.
    ways = [h["line"] for h in holes.values()]
    shapes = [s for s in shapes if s["kind"] in ("coast",) or min(near(s["pts"], w) for w in ways) < 260]
    everything = [p for h in holes.values() for p in h["line"] + list(h["green"])]
    area = box(everything, 230)
    data = {
        "name": chosen["name"], "id": course_id, "origin": [plane.lon, plane.lat], "box": area,
        "units": units or units_at(plane.lon, plane.lat), "holes": [holes[n] for n in sorted(holes)], "shapes": shapes,
        "tags": {k: v for k, v in elements[0].get("tags", {}).items() if k in ("website", "phone", "architect", "start_date", "golf:par")},
        "photo": None, "heights": None, "sea": None, "notes": notes, "fetched": date.today().isoformat(),
    }
    sea_mask(shapes, area, plane, folder, data)
    jobs = [(heights, (plane, area, folder, data))]
    if aerial and in_usa(plane.lon, plane.lat):
        jobs.append((photo, (plane, area, folder, data)))
    with ThreadPoolExecutor(2) as pool:
        for job in [pool.submit(f, *a) for f, a in jobs]:
            job.result()
    save(folder, "course.json", data)
    return data


def start_of(line):
    """The part of a hole where its tees are: from well behind the back tee to the forward tees."""
    return [along(line, -120), line[0], along(line, min(200, path_length(line) * .4))]


def choose(found, course_id, name, title=""):
    if not found:
        raise SystemExit("OpenStreetMap has no holes for this course. Add them with a patch file, see references/data-sources.md.")
    if name:
        hits = [s for s in found if name.lower() in s["name"].lower()]
        if not hits:
            raise SystemExit("No such course here. Choose one of: " + "; ".join(s["name"] for s in found))
        return hits[0]
    own = [s for s in found if s["home"] == course_id] or found
    # Several courses can share one outline, or the course is only a dot on the map. Then its name decides.
    words = set(re.findall(r"\w+", title.lower()))
    return max(own, key=lambda s: len(words & set(re.findall(r"\w+", s["name"].lower()))))


def centre(ring):
    return (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))


def near(pts, line):
    if len(pts) > 2 and inside(line[0], pts):
        return 0
    return min(to_line(p, line)[0] for p in pts)


def units_at(lon, lat):
    """Scorecards in North America, the British Isles and Japan print yards."""
    yards = (-170 < lon < -50 and lat > 14) or (-11 < lon < 2 and 49.8 < lat < 61) or (129 < lon < 146 and 30 < lat < 46)
    return "yd" if yards else "m"


def frame(plane, area):
    """An area on the plane as a Mercator box, and Mercator units per metre."""
    x, y = mercator(plane, [area[0], area[2]], [area[1], area[3]])
    return x[0], y[0], x[1], y[1], 1 / math.cos(math.radians(plane.lat))


def photo(plane, area, folder, data):
    """Aerial photos of the USDA and USGS, public domain, about half a metre per pixel."""
    say("Aerial photo from the USGS ...")
    w, s, e, n, k = frame(plane, area)
    px = max(0.42, (area[2] - area[0]) / 9000, (area[3] - area[1]) / 9000) * k
    cols, rows = int((e - w) / px), int((n - s) / px)
    size = 1500
    parts = [(c, r, min(size, cols - c), min(size, rows - r)) for r in range(0, rows, size) for c in range(0, cols, size)]

    def part(p, sources=((PHOTOS, {"format": "jpgpng", "interpolation": "RSP_BilinearInterpolation"}),), tries=2):
        c, r, pw, ph = p
        ask = {"bbox": f"{w + c * px},{n - (r + ph) * px},{w + (c + pw) * px},{n - r * px}", "bboxSR": 3857, "imageSR": 3857,
               "size": f"{pw},{ph}", "f": "image"}
        for url, more in sources:
            try:
                im = Image.open(io.BytesIO(get(url, {**ask, **more}, timeout=75, tries=tries))).convert("RGB")
                whole.paste(im if im.size == (pw, ph) else im.resize((pw, ph)), (c, r))
                return None
            except Exception:
                pass
        return p

    whole = Image.new("RGB", (cols, rows))
    with ThreadPoolExecutor(4) as pool:
        left = [p for p in pool.map(part, parts) if p]
    if left:
        say(f"{len(left)} of {len(parts)} parts of the photo did not come, asking again ...")
        with ThreadPoolExecutor(2) as pool:
            left = [p for p in pool.map(lambda p: part(p, tries=3), left) if p]
    if left:  # a softer photo from a second server is better than a hole
        with ThreadPoolExecutor(3) as pool:
            gone = [p for p in pool.map(lambda p: part(p, ((PHOTOS_2, {"format": "jpg"}),), 3), left) if p]
        if gone:
            data["notes"].append("The aerial photo did not load. The book uses drawn maps. Run fetch again to retry.")
            return
        data["notes"].append(f"{len(left)} of {len(parts)} parts of the aerial photo are less sharp, because the good server was busy. Run fetch again for a better one.")
    if np.asarray(whole.resize((60, 60))).std() < 4:
        data["notes"].append("The aerial photo is empty here. The book uses drawn maps.")
        return
    whole.save(os.path.join(folder, "photo.jpg"), quality=88)
    data["photo"] = {"file": "photo.jpg", "west": w, "north": n, "px": px, "credit": "USGS and USDA (public domain)"}


def heights(plane, area, folder, data):
    """Heights: one metre laser survey in most of the USA, a coarse world model elsewhere."""
    w, s, e, n, k = frame(plane, area)
    if in_usa(plane.lon, plane.lat):
        say("Heights from the USGS laser survey, this can take a minute ...")
        try:
            step = max(1.0, (area[2] - area[0]) / 3900, (area[3] - area[1]) / 3900) * k
            cols, rows = int((e - w) / step), int((n - s) / step)
            raw = get(HEIGHTS + "/exportImage", {
                "bbox": f"{w},{n - rows * step},{w + cols * step},{n}", "bboxSR": 3857, "imageSR": 3857, "size": f"{cols},{rows}",
                "format": "tiff", "pixelType": "F32", "interpolation": "RSP_BilinearInterpolation", "f": "image"}, timeout=170, tries=4)
            z = np.array(Image.open(io.BytesIO(raw)), dtype=np.float32)
            z[(z < -500) | (z > 9000) | ~np.isfinite(z)] = np.nan
            if np.isnan(z).mean() > 0.6:
                raise RuntimeError("no heights in this area")
            z = np.where(np.isnan(z), np.nanmin(z), z)
            np.savez_compressed(os.path.join(folder, "heights.npz"), z=z)
            survey, fine = survey_at(data["holes"][0]["mid"], data["holes"][-1]["mid"], plane)
            data["heights"] = {"file": "heights.npz", "west": w, "north": n, "px": step, "fine": fine, "survey": survey,
                               "credit": "USGS 3D Elevation Program (public domain)"}
            if not fine:
                data["notes"].append("There is no one metre laser survey here, so the greens have no slope arrows.")
            return
        except Exception as problem:
            data["notes"].append(f"The USGS heights did not load ({problem}), so the greens have no slope arrows. Run fetch again to retry.")
    say("Heights from the world model ...")
    try:
        z = 14
        world = 2 * math.pi * 6378137.0
        size = world / 2 ** z
        col = lambda x: int((x + world / 2) / size)
        row = lambda y: int((world / 2 - y) / size)
        cs, rs = range(col(w), col(e) + 1), range(row(n), row(s) + 1)
        out = np.zeros((256 * len(rs), 256 * len(cs)), np.float32)
        for i, r in enumerate(rs):
            for j, c in enumerate(cs):
                a = np.asarray(Image.open(io.BytesIO(get(TILES.format(z=z, x=c, y=r)))).convert("RGB"), dtype=np.float32)
                out[i * 256:i * 256 + 256, j * 256:j * 256 + 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
        np.savez_compressed(os.path.join(folder, "heights.npz"), z=out)
        data["heights"] = {"file": "heights.npz", "west": cs[0] * size - world / 2, "north": world / 2 - rs[0] * size, "px": size / 256,
                           "fine": False, "survey": None, "credit": "Mapzen terrain tiles on AWS (SRTM, Copernicus and national data)"}
    except Exception as problem:
        data["notes"].append(f"No heights ({problem}). The book shows real distances only.")


def survey_at(a, b, plane):
    """Which survey the heights come from, and whether it is good enough for greens."""
    best = None
    for p in (a, b):
        lon, lat = plane.lonlat(*p)
        try:
            info = json.loads(get(HEIGHTS + "/identify", {
                "geometry": json.dumps({"x": lon, "y": lat, "spatialReference": {"wkid": 4326}}), "geometryType": "esriGeometryPoint",
                "returnGeometry": "false", "returnCatalogItems": "true", "f": "json"}, timeout=90, tries=3))
            items = [f["attributes"] for f in info["catalogItems"]["features"]]
        except Exception:
            continue
        fine = [i for i in items if i.get("ProductName") and i["LowPS"] <= 1.5]
        if not fine:
            return None, False
        best = max(fine, key=lambda i: i.get("EndDate") or 0)
    if not best:
        return None, False
    years = sorted({y for y in (year(best.get("StartDate")), year(best.get("EndDate"))) if y})
    return " to ".join(years) or None, True


def year(value):
    if not value:
        return None
    text = str(value)
    if re.match(r"^(19|20)\d{6}$", text):
        return text[:4]
    return str(datetime.fromtimestamp(value / 1000).year) if isinstance(value, (int, float)) and value > 1e11 else None


def sea_mask(shapes, area, plane, folder, data):
    """OpenStreetMap draws only the shore, with the water on its right. Fill the sea from there."""
    coast = [s["pts"] for s in shapes if s["kind"] == "coast"]
    if not coast:
        return
    step, pad = 2.0, 60
    x0, y1 = area[0] - pad, area[3] + pad
    size = (int((area[2] - area[0] + 2 * pad) / step), int((area[3] - area[1] + 2 * pad) / step))
    im = Image.new("I", size, 0)
    d = ImageDraw.Draw(im)
    to = lambda p: ((p[0] - x0) / step, (y1 - p[1]) / step)
    for line in coast:
        d.line([to(p) for p in line], fill=1, width=2)
    # Every closed region gets a number. Its shore votes: water lies on the right of the line, land on the left.
    votes, regions = {}, 1
    for line in coast:
        for a, b in zip(line, line[1:]):
            long = dist(a, b)
            if long < 4:
                continue
            ahead = unit(a, b)
            side = left_of(ahead)
            parts = max(1, int(long / 40))
            for k, sign in ((k, sign) for k in range(parts) for sign in (1, -1)):
                m = (k + .5) * long / parts
                q = to((a[0] + ahead[0] * m - sign * side[0] * 6, a[1] + ahead[1] * m - sign * side[1] * 6))
                q = (int(q[0]), int(q[1]))
                if not (0 <= q[0] < size[0] and 0 <= q[1] < size[1]) or im.getpixel(q) == 1:
                    continue
                if im.getpixel(q) == 0:
                    regions += 1
                    ImageDraw.floodfill(im, q, regions)
                votes[im.getpixel(q)] = votes.get(im.getpixel(q), 0) + sign * long / parts
    a = np.asarray(im)
    wet = np.isin(a, [r for r, v in votes.items() if v > 0])
    if wet.mean() > 0.002:
        out = Image.fromarray(np.where(wet, 255, 0).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
        out.save(os.path.join(folder, "sea.png"))
        data["sea"] = {"file": "sea.png", "x0": x0, "y1": y1, "step": step}


def weather(folder, day, units):
    """Hourly forecast of Open-Meteo, up to 16 days ahead, anywhere."""
    c = load(folder, "course.json")
    lon, lat = c["origin"]
    ahead = (date.fromisoformat(day) - date.today()).days
    if not -1 <= ahead <= 15:
        return None
    try:
        raw = json.loads(get("https://api.open-meteo.com/v1/forecast", {
            "latitude": f"{lat:.3f}", "longitude": f"{lon:.3f}", "timezone": "auto", "start_date": day, "end_date": day,
            "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code,wind_speed_10m,wind_direction_10m,wind_gusts_10m",
            "daily": "sunrise,sunset", "temperature_unit": "fahrenheit" if units == "yd" else "celsius",
            "wind_speed_unit": "mph" if units == "yd" else "kmh"}, timeout=40))
    except Exception as problem:
        say(f"No forecast ({problem}).")
        return None
    h = raw["hourly"]
    out = {"day": day, "read": datetime.now().strftime("%Y-%m-%d %H:%M"), "sunrise": raw["daily"]["sunrise"][0][-5:], "sunset": raw["daily"]["sunset"][0][-5:],
           "speed": "mph" if units == "yd" else "km/h", "degrees": "F" if units == "yd" else "C", "credit": "Open-Meteo (CC BY 4.0)",
           "hours": [{"hour": i, "temp": h["temperature_2m"][i], "rain": h["precipitation_probability"][i], "mm": h["precipitation"][i],
                      "code": h["weather_code"][i], "wind": h["wind_speed_10m"][i], "from": h["wind_direction_10m"][i],
                      "gust": h["wind_gusts_10m"][i]} for i in range(len(h["time"]))]}
    save(folder, "weather.json", out)
    return out


def save(folder, name, data):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1 if name == "book.json" else None,
                  default=lambda o: float(o) if isinstance(o, np.floating) else o)


def load(folder, name, missing=None):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        if missing is not None:
            return missing
        raise SystemExit(f"{path} is missing. Run the fetch command first.")
    with open(path, encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path} is not valid JSON: {e}")


def grids(folder, c):
    """Open the photo, the heights and the sea of a course."""
    out = {}
    p = c.get("photo")
    if p:
        out["photo"] = Grid(np.asarray(Image.open(os.path.join(folder, p["file"])).convert("RGB")), p["west"], p["north"], p["px"])
    h = c.get("heights")
    if h:
        out["heights"] = Grid(np.load(os.path.join(folder, h["file"]))["z"], h["west"], h["north"], h["px"])
    s = c.get("sea")
    if s:
        out["sea"] = (np.asarray(Image.open(os.path.join(folder, s["file"])).convert("L")), s["x0"], s["y1"], s["step"])
    return out


