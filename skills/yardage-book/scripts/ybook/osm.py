"""Golf courses from OpenStreetMap: the questions for its Overpass service, and
how to turn an answer into holes in playing order. Volunteers map courses in many
ways, so whatever had to be guessed ends up in a warning."""
import json
import re
import time
from collections import Counter, defaultdict

from .geo import along, area, box, centroid, dist, inside, path_length, to_line, to_ring
from .net import get, post, say

SERVERS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
PLACES = "https://nominatim.openstreetmap.org/search"

GOLF = {
    "fairway": "fairway", "green": "green", "tee": "tee", "bunker": "bunker", "rough": "rough",
    "driving_range": "range", "water_hazard": "water", "lateral_water_hazard": "water",
    "cartpath": "path", "path": "path", "clubhouse": "building",
}
NATURAL = {"sand": "sand", "beach": "sand", "water": "water", "wood": "trees", "tree_row": "trees",
           "scrub": "scrub", "heath": "scrub", "coastline": "coast"}
LONGEST_HOLE, LONGEST_WALK = 1200, 800
COMMON = re.compile(r"^(golf|course|club|links|country|the|of|and|at|gc|cc)$", re.I)


def ask(query):
    problem = None
    # The first server is the good one, but it makes busy users wait. So come back to it after the others.
    for server, wait, limit in ((SERVERS[0], 0, 80), (SERVERS[1], 2, 40), (SERVERS[0], 15, 80), (SERVERS[2], 0, 40), (SERVERS[0], 30, 90)):
        time.sleep(wait)
        try:
            answer = json.loads(post(server, {"data": query}, timeout=limit, tries=1))
            if re.search(r"error|timed out", answer.get("remark", ""), re.I):
                raise RuntimeError(answer["remark"])
            return answer["elements"]
        except Exception as e:
            problem = e
            say("OpenStreetMap is busy, trying again ...")
    raise SystemExit(f"OpenStreetMap did not answer ({problem}). Wait a minute and try again.")


def find(name=None, near=None, km=5):
    """Golf courses by name, or around (lat, lon). A name with the town in it works too."""
    found = search(name, near, km)
    if not found and name:
        places = json.loads(get(PLACES, {"q": name, "format": "jsonv2", "limit": 5}))
        if not places:
            shorter = " ".join(w for w in name.split() if not COMMON.match(w) and w.lower() not in ("old", "new", "north", "south", "east", "west"))
            places = json.loads(get(PLACES, {"q": shorter, "format": "jsonv2", "limit": 5})) if shorter else []
        if places:
            words = {w.lower() for w in re.findall(r"\w+", name)}
            found = search(None, (float(places[0]["lat"]), float(places[0]["lon"])), 8)
            found.sort(key=lambda r: -len(words & {w.lower() for w in re.findall(r"\w+", r["name"])}))
    return found


def search(name, near, km):
    if near:
        what = f"(around:{int(km * 1000)},{near[0]:.6f},{near[1]:.6f})"
    else:
        words = [re.sub(r"[^\w]", ".", w) for w in name.split() if re.search(r"\w", w)]
        words = [w for w in words if not COMMON.match(w)] or words
        if not words:
            raise SystemExit("Give the name of the course.")
        what = "".join(f'["name"~"{w}",i]' for w in words[:8])
    found = ask(f'[out:json][timeout:25];nwr["leisure"="golf_course"]{what};out tags center 60;')
    out = []
    for e in found:
        t, c = e.get("tags", {}), e.get("center", e)
        if "lat" in c:
            place = ", ".join(t[k] for k in ("addr:city", "addr:state", "addr:country") if k in t)
            out.append({"id": f"{e['type']}/{e['id']}", "name": t.get("name", "Unnamed course"), "place": place,
                        "lat": c["lat"], "lon": c["lon"], "site": t.get("website") or t.get("contact:website", "")})
    return out


def download(course_id):
    """The outline of a course and everything drawn in and around it."""
    kind, _, number = course_id.partition("/")
    if kind not in ("node", "way", "relation") or not number.isdigit():
        raise SystemExit(f"'{course_id}' is not a course id. Use one from the find command, such as way/123.")
    top = ask(f"[out:json][timeout:25];{kind}({number});out geom;")
    if not top:
        raise SystemExit(f"OpenStreetMap has nothing with the id {course_id}.")
    pts = [p for ring in raw_lines(top[0]) for p in ring]
    pad = 0.0025
    if kind == "node":
        pts, pad = [(top[0]["lon"], top[0]["lat"])], 0.014
    w, s, e, n = box(pts, pad)
    b = f"({s:.6f},{w:.6f},{n:.6f},{e:.6f})"
    golf = "|".join(["hole", *GOLF])
    natural = "|".join(k for k in NATURAL if k != "coastline")
    # The shore has to run past the edge of the map, or the sea cannot be filled in.
    wide = f"({s - .02:.6f},{w - .03:.6f},{n + .02:.6f},{e + .03:.6f})"
    rest = ask(f"""[out:json][timeout:60][maxsize:67108864];
(way["golf"~"^({golf})$"]{b};relation["golf"~"^({golf})$"]{b};
way["natural"~"^({natural})$"]{b};relation["natural"~"^({natural})$"]{b};
way["landuse"="forest"]{b};way["waterway"~"^(river|stream|ditch|canal)$"]{b};way["building"]{b};
way["natural"="coastline"]{wide};way["leisure"="golf_course"]{b};relation["leisure"="golf_course"]{b};);out geom qt;""")
    seen, out = set(), []
    for x in top + rest:
        if (x["type"], x["id"]) not in seen:
            seen.add((x["type"], x["id"]))
            out.append(x)
    return out


# Shapes

def raw_lines(e):
    """Lines or rings of an element, in lon and lat. Parts of a ring are put together."""
    good = lambda g: [(p["lon"], p["lat"]) for p in g or [] if p]
    if e["type"] != "relation":
        return [good(e.get("geometry"))]
    parts = [good(m.get("geometry")) for m in e.get("members", []) if m.get("type") == "way" and m.get("role") != "inner"]
    parts = [p for p in parts if len(p) > 1]
    rings = []
    while parts:
        line = parts.pop()
        while line[0] != line[-1]:
            k = next((i for i, p in enumerate(parts) if line[-1] in (p[0], p[-1])), None)
            if k is None:
                break
            nxt = parts.pop(k)
            line = line + (nxt if nxt[0] == line[-1] else nxt[::-1])[1:]
        rings.append(line)
    return rings


def shapes_of(elements, plane):
    out = []
    for e in elements:
        t = e.get("tags", {})
        kind = GOLF.get(t.get("golf")) or NATURAL.get(t.get("natural"))
        if not kind and t.get("landuse") == "forest":
            kind = "trees"
        if not kind and "waterway" in t:
            kind = "stream"
        if not kind and "building" in t:
            kind = "building"
        if not kind:
            continue
        for line in raw_lines(e):
            pts = [plane.xy(*p) for p in line]
            ring = len(pts) > 3 and pts[0] == pts[-1]
            if kind in ("path", "stream", "coast"):
                if len(pts) > 1:
                    out.append({"kind": kind, "pts": pts})
            elif ring:
                out.append({"kind": kind, "pts": pts[:-1]})
            elif len(pts) > 1 and kind == "water":
                out.append({"kind": "stream", "pts": pts})
            elif len(pts) > 1 and kind == "trees":
                out.append({"kind": "treeline", "pts": pts})
    return out


# Holes

class Hole:
    def __init__(self, n, key, line, par, hcp, home):
        self.n, self.key, self.line, self.par, self.hcp, self.home = n, key, line, par, hcp, home

    tee = property(lambda s: s.line[0])
    end = property(lambda s: s.line[-1])


def number_of(t, twice):
    """The number of a hole and the name of its course, from '7', 'Black - 1', 'A3' or 'West Hole 2'."""
    said = t.get("golf:course:name") or t.get("course:name") or ""
    ref, name = t.get("ref", "").strip(), t.get("name", "").strip()

    def words(s):
        s = re.sub(r"\b(hole|trou|loch|hoyo|buca|no|nr)\b|n°|[^\w' ]", " ", s, flags=re.I)
        return re.sub(r"[\s_]+", " ", s).strip()

    pair = re.match(r"^(\d{1,2})\s*/\s*(\d{1,2})$", ref)
    if pair and not twice:
        return int(pair[1]), said or f"{pair[2]} holes"
    in_ref = re.search(r"\d{1,2}", ref)
    in_name = re.match(r"^(\D*)(\d{1,2})(?!\d)", name)
    n = int(in_ref[0]) if in_ref else int(in_name[2]) if in_name else None
    from_ref = words(re.sub(r"[\d/]+", " ", ref))
    from_name = words(in_name[1]) if in_name and int(in_name[2]) == n else ""
    if n is not None and twice:
        n = (n - 1) % 9 + 1
    return n, said or from_ref or from_name


def from_tee(line, tees, greens):
    """Turn a line round that was drawn from the green to the tee."""
    on = lambda p, shapes: any(to_ring(p, s) < 5 for s in shapes)
    if on(line[-1], greens):
        return line
    if on(line[0], greens) or (on(line[-1], tees) and not on(line[0], tees)):
        return line[::-1]
    return line


def hole_lines(elements, plane, shapes, outlines):
    mapped = [e for e in elements if e["type"] == "way" and e.get("tags", {}).get("golf") == "hole"]
    # "3/18" is hole 3 of 18 on some maps, "3/12" a nine that is played twice on others.
    pairs = [re.match(r"^(\d+)\s*/\s*(\d+)$", e["tags"].get("ref", "")) for e in mapped]
    twice = sum(1 for m in pairs if m and int(m[2]) - int(m[1]) == 9) > len(mapped) / 2
    greens = [s["pts"] for s in shapes if s["kind"] == "green"]
    tees = [s["pts"] for s in shapes if s["kind"] == "tee"]
    holes = []
    for e in mapped:
        t = e["tags"]
        line = [plane.xy(p["lon"], p["lat"]) for p in e.get("geometry", []) if p]
        if len(line) < 2 or path_length(line) < 20 or line[0] == line[-1]:
            continue
        mid = along(line, path_length(line) / 2)
        homes = sorted((o for o in outlines if any(inside(mid, r) for r in o["rings"])), key=lambda o: o["area"])
        par = re.match(r"^([3-7])(?!\d)", t.get("par", ""))
        hcp = re.match(r"^\d{1,2}$", t.get("handicap", t.get("golf:handicap", "")))
        n, key = number_of(t, twice)
        holes.append(Hole(n, key, from_tee(line, tees, greens), int(par[1]) if par else None,
                          int(hcp[0]) if hcp else None, homes[0]["id"] if homes else None))
    return once([h for h in join_parts(holes) if path_length(h.line) <= LONGEST_HOLE])


def same(a, b):
    return a is not b and a.n is not None and a.n == b.n and a.key == b.key


def join_parts(holes):
    """Put a hole together that was drawn in two parts."""
    used = set()
    for a in holes:
        b = next((x for x in holes if same(a, x) and id(x) not in used and dist(a.end, x.tee) < 15), None)
        if b and id(a) not in used:
            used.add(id(b))
            a.line, a.par, a.hcp = a.line + b.line[1:], a.par or b.par, a.hcp or b.hcp
    return [h for h in holes if id(h) not in used]


def once(holes):
    """Drop the second line of a hole that was mapped twice, keep the longer one."""
    kept = []
    for h in sorted(holes, key=lambda h: -path_length(h.line)):
        if not any(same(k, h) and dist(k.end, h.end) < 30 and to_line(h.tee, k.line)[0] < 40 for k in kept):
            kept.append(h)
    return kept


def walk(a, b):
    return dist(a.end, b.tee) + (0 if a.home == b.home else 300)


def chains(holes):
    """Several courses can use the same numbers. Follow each from green to next tee."""
    every = []
    for n in range(1, 37):
        left = [h for h in holes if h.n == n]
        steps = []
        for c in every:
            gap = n - c[-1].n
            steps += [(gap, walk(c[-1], h), c, h) for h in left if walk(c[-1], h) < LONGEST_WALK * gap]
        grown = set()
        for _, _, c, h in sorted(steps, key=lambda s: s[:2]):
            if h in left and id(c) not in grown:
                c.append(h)
                left.remove(h)
                grown.add(id(c))
        every += [[h] for h in left]
    return [{"key": c[0].key, "holes": {h.n: h for h in c}} for c in every]


def home_of(s):
    return Counter(h.home for h in s["holes"].values()).most_common(1)[0][0]


def total_of(s):
    top = max(s["holes"])
    if top == len(s["holes"]) and top in (6, 12):
        return top
    return next((t for t in (9, 18, 27, 36) if t >= top), 36)


def merge(sets):
    """Sets that fill each other's gaps are one course that was tagged in two ways."""
    out = []
    for s in sorted(sets, key=lambda s: -len(s["holes"])):
        for o in out:
            size = len(o["holes"]) + len(s["holes"])
            if home_of(o) == home_of(s) and not set(o["holes"]) & set(s["holes"]) and (
                    o["key"] == s["key"] or not o["key"] or not s["key"]
                    or (size == 18 and max([*o["holes"], *s["holes"]]) == 18)):
                if o["key"] != s["key"]:
                    o["key"] = "" if o["key"] and s["key"] else o["key"] or s["key"]
                o["holes"].update(s["holes"])
                break
        else:
            out.append(s)
    return out


def courses_in(elements, plane, shapes):
    """All courses on this piece of map. Each has a name and holes by number."""
    outlines = []
    for e in elements:
        if e.get("tags", {}).get("leisure") == "golf_course" and e["type"] != "node":
            rings = [[plane.xy(*p) for p in r[:-1]] for r in raw_lines(e) if len(r) > 3 and r[0] == r[-1]]
            outlines.append({"id": f"{e['type']}/{e['id']}", "name": e["tags"].get("name", ""), "rings": rings,
                             "area": sum(area(r) for r in rings)})
    holes = hole_lines(elements, plane, shapes, outlines)
    groups = defaultdict(list)
    for h in holes:
        if h.n and h.n <= 36:
            groups[h.key.lower()].append(h)
    sets = merge([c for g in groups.values() for c in chains(g)])
    loose = [h for h in holes if not h.n]
    for s in sets:
        s["guessed"] = []
        for n in range(1, total_of(s) + 1):
            before, after = s["holes"].get(n - 1), s["holes"].get(n + 1)
            if n in s["holes"] or not (before or after):
                continue
            cost = lambda h: max(walk(before, h) if before else 0, walk(h, after) if after else 0)
            best = min((h for h in loose if cost(h) < LONGEST_WALK / 2), key=cost, default=None)
            if best:
                loose.remove(best)
                s["holes"][n] = best
                s["guessed"].append(n)
    names = {o["id"]: o["name"] for o in outlines}
    out = []
    for s in sets:
        if len(s["holes"]) < 3:
            continue
        site, key = names.get(home_of(s)) or "", "" if re.match(r"^\d", s["key"]) else s["key"]
        name = site if not key or f" {key} ".lower() in f" {site} ".lower() else f"{site}, {key}" if site else key
        out.append({"name": name or "Unnamed course", "home": home_of(s), "total": total_of(s), "guessed": s["guessed"],
                    "holes": dict(sorted(s["holes"].items()))})
    out.sort(key=lambda s: (-len(s["holes"]), -sum(path_length(h.line) for h in s["holes"].values())))
    taken = Counter()
    for s in out:
        taken[s["name"]] += 1
        if taken[s["name"]] > 1:
            s["name"] += f", course {taken[s['name']]}"
    return out, outlines


def green_for(line, greens):
    """The green at the end of a hole line, and its middle. A double green keeps the end of the line as its middle."""
    near = [(to_ring(line[-1], g), g) for g in greens]
    near = [x for x in near if x[0] < 25]
    if not near:
        return None, line[-1]
    ring = min(near, key=lambda x: x[0])[1]
    c = centroid(ring)
    if inside(line[-1], ring) and (area(ring) > 1500 or not inside(c, ring)):
        return ring, line[-1]
    return ring, c if inside(c, ring) else line[-1]

