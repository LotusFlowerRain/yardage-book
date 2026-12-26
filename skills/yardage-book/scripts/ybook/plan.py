"""Works out the numbers of every hole: where each shot lands, what is in the way,
how far it really plays, how the green falls and where the wind comes from."""
import math

import numpy as np

from .fetch import mercator
from .geo import (YARD, Plane, add, along, area, bearing, box, cuts, dist, inside, left_of, path_length, to_line, to_ring,
                  turn, unit)


class Course:
    """The map of a course together with the player's book.json."""

    def __init__(self, data, grids, book):
        self.data, self.grids, self.book = data, grids, book
        self.units = book.get("units") or data["units"]
        self.u = YARD if self.units == "yd" else 1.0
        self.plane = Plane(*data["origin"])
        self.shapes = [{**s, "pts": [tuple(p) for p in s["pts"]], "box": box(s["pts"])} for s in data["shapes"]]
        self.holes = {h["n"]: h for h in data["holes"]}
        self.fine = bool(data.get("heights") and data["heights"]["fine"])
        self.tees = book.get("tees") or []
        self.main = book.get("main_tee") or (self.tees[0]["name"] if self.tees else None)
        self.clubs = [c for c in book.get("clubs", []) if c.get("yards")]

    def height(self, p):
        """Metres above the sea, the average of a few square metres."""
        g = self.grids.get("heights")
        if g is None:
            return None
        a = np.array([(p[0] + dx, p[1] + dy) for dx in (-2, 0, 2) for dy in (-2, 0, 2)])
        return float(np.mean(g.at(*mercator(self.plane, a[:, 0], a[:, 1]))))

    def in_sea(self, p):
        s = self.grids.get("sea")
        if s is None:
            return False
        a, x0, y1, step = s
        r, c = int((y1 - p[1]) / step), int((p[0] - x0) / step)
        return 0 <= r < a.shape[0] and 0 <= c < a.shape[1] and a[r, c] > 127

    def around(self, kinds, line, metres):
        """Shapes of some kinds close to a line."""
        b = box(line, metres)
        for s in self.shapes:
            if s["kind"] in kinds and not (s["box"][0] > b[2] or s["box"][2] < b[0] or s["box"][1] > b[3] or s["box"][3] < b[1]):
                yield s

    # Clubs. "today" is what a club goes on the day, when the player wrote that down.

    def length_of(self, name):
        for c in self.clubs:
            if c["name"].lower() == str(name).lower():
                return reach(c)
        raise SystemExit(f"'{name}' is not in the list of clubs: {', '.join(c['name'] for c in self.clubs)}")

    def usable(self, on_tee):
        """The driver stays in the bag once the ball is on the ground."""
        return self.clubs if on_tee else [c for c in self.clubs if "driver" not in c["name"].lower()] or self.clubs

    def longest(self, on_tee=True):
        return max(self.usable(on_tee), key=reach)

    def club_for(self, yards, on_tee=False):
        """The club that comes closest. Exactly between two clubs it takes the longer one."""
        return min(self.usable(on_tee), key=lambda c: (abs(reach(c) - yards), -reach(c)))["name"]


def reach(club):
    return club.get("today") or club["yards"]


def par_of(course, h):
    return course.book.get("holes", {}).get(str(h["n"]), {}).get("par") or h.get("par") or 4


# Tees and the way to the green

def tee_spots(course, h, card):
    """Where each colour stands: on the tee whose distance to the green fits the
    scorecard, or the right distance back along the hole when no tee fits."""
    line = [tuple(p) for p in h["line"][:-1]] + [tuple(h["mid"])]
    total = path_length(line)
    ahead = unit(line[0], line[1])
    pads = []
    for ring in h["tees"]:
        ring = [tuple(p) for p in ring]
        c = (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
        pads.append({"ring": ring, "c": c, "left": path_length(route(h, c)), "half": max(dist(a, b) for a in ring for b in ring) / 2})
    taken, out = [], {}
    for t in sorted(course.tees, key=lambda t: -(card.get(t["name"]) or 0)):
        if not card.get(t["name"]):
            continue
        want = card[t["name"]] * course.u
        best = min(pads, key=lambda s: max(0, abs(s["left"] - want) - s["half"]) + abs(s["left"] - want) * .05, default=None)
        if best and abs(best["left"] - want) < best["half"] + 11:
            # A long tee holds several colours, so move along it to the right distance, but not off the tee.
            toward = unit(best["c"], route(h, best["c"])[1])
            shift = best["left"] - want
            p = next((q for q in (add(best["c"], toward, shift * k / 10) for k in range(10, 0, -1)) if inside(q, best["ring"])), best["c"])
        else:
            p = along(line, total - want)
        while any(dist(p, q) < 4.5 for q in taken):
            p = add(p, ahead, 2.0)
        taken.append(p)
        out[t["name"]] = p
    return out or {"Tee": line[0]}


def route(h, tee):
    """The way from this tee: the corners on the map that are still ahead, then the green."""
    mid = tuple(h["mid"])
    corners = []
    for p in (tuple(p) for p in h["line"][1:-1]):
        if dist(p, tee) > 60 and dist(p, mid) > 25 and dist(p, mid) < dist(tee, mid) + 5 and (not corners or dist(p, corners[-1]) > 25):
            corners.append(p)
    return [tee, *corners, mid]


# Shots

def landing(course, start, metres, way):
    """Where a shot of this length comes down: the middle of the fairway at that
    distance, close to the way of the hole. Also how wide the fairway is there."""
    done = to_line(start, way)[1]
    lo, hi = done, done + metres * 1.6
    for _ in range(30):  # the point on the way that is this far from the ball
        m = (lo + hi) / 2
        lo, hi = (m, hi) if dist(start, along(way, m)) < metres else (lo, m)
    aim = add(start, unit(start, along(way, hi)), metres)
    d = unit(start, aim)
    fairways = [s["pts"] for s in course.around(("fairway",), [aim], 60)]
    sand = [s["pts"] for s in course.around(("bunker",), [aim], 60)]
    runs, now = [], []
    step = 1.0 if metres > 120 else 2.0
    angles = np.arange(-24, 24 + step / 2, step)
    for k, deg in enumerate(angles):
        p = add(start, turn(d, deg), metres)
        ok = any(inside(p, f) for f in fairways) and not any(inside(p, s) for s in sand)
        if ok:
            now.append(p)
        if now and (not ok or k == len(angles) - 1):
            runs.append(now)
            now = []
    if runs:
        run = min(runs, key=lambda r: min(dist(p, aim) for p in r))
        if min(dist(p, aim) for p in run) < 45:
            p = run[len(run) // 2]
            if dist(p, aim) > 22:  # a very wide fairway may belong to two holes
                p = min(run, key=lambda q: dist(q, p) + 2 * max(0, dist(q, aim) - 14))
            return p, dist(run[0], run[-1])
    return aim, 0.0


def danger(course, p, d):
    """How bad it is to miss a landing spot by a few metres. d is the direction of the shot."""
    side = left_of(d)
    cost = 0.0
    spots = ((0, 0, 60), (0, 12, 16), (0, -12, 16), (11, 0, 26), (-11, 0, 26), (18, 0, 8), (-18, 0, 8))
    for s in course.around(("bunker", "water", "stream"), [p], 45):
        for a, c, weight in spots:
            q = add(add(p, d, a), side, c)
            if (to_line(q, s["pts"])[0] < 3) if s["kind"] == "stream" else inside(q, s["pts"]):
                cost += weight * (1 if s["kind"] == "bunker" else 1.6)
    for a, c, weight in ((0, 0, 200), (0, 20, 45), (0, -20, 45), (16, 0, 60), (28, 0, 25)):
        if course.in_sea(add(add(p, d, a), side, c)):
            cost += weight
    return cost


def safest(course, h, start, way, first, wedge):
    """Off the tee the longest club that lands in a safe place. After that the club
    that leaves about a full wedge."""
    left = path_length(way) - to_line(start, way)[1]
    best = None
    for c in course.usable(first):
        metres = reach(c) * course.u
        if metres > left - 25 * course.u or reach(c) < 90:
            continue
        p, wide = landing(course, start, metres, way)
        rest = dist(p, way[-1]) / course.u
        if first:
            value = reach(c) - (35 if rest < 45 else 0)
        else:  # up to a full wedge every yard closer helps a lot, after that a little, and the last forty are awkward
            value = 150 - max(0, rest - wedge) * .9 + reach(c) * .1 - (20 if rest < 40 else 0)
        value -= danger(course, p, unit(start, p)) + (45 if wide == 0 else 18 if wide < 17 else 0)
        if best is None or value > best[0]:
            best = (value, c["name"], p, wide)
    return best and best[1:]


def shots(course, h, tee, words, wanted=None, like=None):
    """All shots from a tee to the middle of the green. `wanted` is a list of clubs
    from book.json, `like` the plan of the main tee, so that all tees aim at the same spots."""
    way = route(h, tee)
    mid, par = way[-1], par_of(course, h)
    wedge = words.get("leave") or reach(min(course.clubs, key=lambda c: abs(reach(c) - .43 * reach(course.longest()))))
    out, start = [], tee
    for k in range(8):
        on_tee = k == 0
        real, plays = dist(start, mid) / course.u, plays_like(course, start, mid)
        if wanted:
            last = k == len(wanted) - 1
            name = wanted[k] if str(wanted[k]).lower() != "auto" else None
        else:
            last = plays <= reach(course.longest(on_tee)) + 8
            if on_tee and par > 3:
                last = False
            if par >= 5 and k == 1 and real > wedge + 25:  # go for the green only with a club that gets there
                last = last and words.get("go_for_it", plays <= reach(course.longest(False)) - 5)
            name = None
        spot = None
        if not last and real >= 35 and k < 7:
            if name:
                spot = (name, *landing(course, start, course.length_of(name) * course.u, way))
            elif like and k < len(like):
                same = on_tee and like[0]["club"] == course.longest()["name"]
                name = like[0]["club"] if same else course.club_for(dist(start, like[k]["to"]) / course.u, on_tee)
                spot = (name, *landing(course, start, course.length_of(name) * course.u, way))
            else:
                spot = safest(course, h, start, way, on_tee, wedge)
        if spot is None:
            out.append({"club": name or course.club_for(plays, on_tee), "from": start, "to": mid, "real": round(real), "plays": round(plays), "last": True})
            return out
        name, p, wide = spot
        out.append({"club": name, "from": start, "to": p, "real": round(dist(start, p) / course.u), "wide": round(wide / course.u),
                    "last": False, "danger": round(danger(course, p, unit(start, p)))})
        start = p
    return out


def plays_like(course, a, b):
    """The distance with the hill in it: one more for every yard up, one less for every yard down."""
    real = dist(a, b) / course.u
    ha, hb = course.height(a), course.height(b)
    if ha is None or hb is None or abs(hb - ha) > 90:
        return real
    return real + (hb - ha) / course.u


def hazards(course, h, tee, first):
    """Trouble that the first shot can reach, as distances from the main tee."""
    end, short = first["to"], first["last"]
    d = unit(tee, end)
    longest = max((reach(c) for c in course.clubs), default=230) * course.u
    ring = [tuple(p) for p in h["green"]]
    others = [x["line"] for x in course.holes.values() if x is not h]
    out = []
    for s in course.around(("bunker", "water", "stream"), [tee, add(tee, d, longest + 50)], 60):
        pts = s["pts"]
        c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        own = min(to_line(c, h["line"])[0], to_line(c, [tee, end])[0])
        if s["kind"] == "bunker" and own > 20 and any(to_line(c, x)[0] < own for x in others):
            continue  # it belongs to the next hole
        if s["kind"] == "bunker" and not short and min(to_ring(p, ring) for p in pts) < 14:
            continue  # greenside sand is on the green page
        off = [(p[0] - tee[0]) * -d[1] + (p[1] - tee[1]) * d[0] for p in pts]
        ahead = [(p[0] - tee[0]) * d[0] + (p[1] - tee[1]) * d[1] for p in pts]
        if max(ahead) < 40:
            continue
        across = min(off) < 8 and max(off) > -8
        gap = 0 if across else min(abs(v) for v in off)
        if (short or s["kind"] == "stream") and not across:
            continue
        if s["kind"] == "stream" or (across and s["kind"] == "water"):
            hits = [x for x in (crossings(tee, d, pts) if s["kind"] == "stream" else cuts(tee, d, pts)) if x > 0]
            if not hits:
                continue
            close, far = hits[0], hits[-1]
        else:
            front = [p for p, a in zip(pts, ahead) if a > 0]
            close, far = min(dist(tee, p) for p in front), max(dist(tee, p) for p in front)
        if gap > 34 or close > (dist(tee, end) - 5 if short else longest + 38):
            continue
        carry = across and far < dist(tee, end) - 4
        metres = far if carry else close
        if metres / course.u < 60:
            continue
        value = abs(metres - dist(tee, end)) + gap * 1.2 - (0 if s["kind"] == "bunker" else 40) + (25 if s["kind"] != "stream" and area(pts) < 40 else 0)
        out.append({"kind": s["kind"], "yards": round(metres / course.u), "carry": carry, "at": min(pts, key=lambda p: abs(dist(tee, p) - metres)),
                    "side": 1 if sum(off) > 0 else -1, "gap": round(gap / course.u), "value": value,
                    "past": round(far / course.u)})
    if not short:  # the sea has no shape on the map, so walk along the line of the shot until it gets wet
        wet = next((m for m in range(60, int(longest + 40), 2) if course.in_sea(add(tee, d, m))), None)
        if wet:
            dry = next((m for m in range(wet, int(dist(tee, end)), 2) if not course.in_sea(add(tee, d, m))), None)
            metres = dry or wet
            out.append({"kind": "water", "yards": round(metres / course.u), "carry": bool(dry), "at": add(tee, d, metres), "side": -1, "gap": 0, "value": -99, "past": round((dry or wet) / course.u)})
    out.sort(key=lambda x: x["value"])
    kept = []
    for x in out:
        if all(abs(x["yards"] - k["yards"]) > 14 or x["side"] != k["side"] for k in kept):
            kept.append(x)
    return kept


def crossings(p, d, line):
    """Where a straight shot crosses an open line such as a stream, in metres from p."""
    n = left_of(d)
    out = []
    for a, b in zip(line, line[1:]):
        sa = (a[0] - p[0]) * n[0] + (a[1] - p[1]) * n[1]
        sb = (b[0] - p[0]) * n[0] + (b[1] - p[1]) * n[1]
        if (sa > 0) != (sb > 0):
            t = sa / (sa - sb)
            out.append((a[0] + (b[0] - a[0]) * t - p[0]) * d[0] + (a[1] + (b[1] - a[1]) * t - p[1]) * d[1])
    return sorted(out)


# Greens

def green_facts(course, h, start):
    """Depth, edges, bunkers around it, and how it falls, seen from where the player comes."""
    mid, ring = tuple(h["mid"]), [tuple(p) for p in h["green"]]
    d = unit(start, mid)
    c, w = cuts(mid, d, ring), cuts(mid, left_of(d), ring)
    front, back = max((x for x in c if x < 0), default=-10), min((x for x in c if x > 0), default=10)
    left, right = min((x for x in w if x > 0), default=10), max((x for x in w if x < 0), default=-10)
    around = []
    for s in course.around(("bunker", "water"), ring, 14):
        if min(to_ring(p, ring) for p in s["pts"]) < 14:
            close = [p for p in s["pts"] if to_ring(p, ring) < 16]
            q = (sum(p[0] for p in close) / len(close), sum(p[1] for p in close) / len(close))
            around.append({"kind": s["kind"], "where": where((q[0] - mid[0], q[1] - mid[1]), d)})
    out = {"front": round(front / course.u), "back": round(back / course.u), "wide": round((left - right) / course.u),
           "dir": d, "around": around, "feet": int(round(area(ring) * 10.764, -2)), "tilt": None}
    if course.fine and h.get("drawn", True):
        f = field(course, ring)
        if f:
            out.update(f, falls=falls(f["down"], d) if f["overall"] >= .7 else [])
    return out


def where(v, d):
    """'front left', 'back' and so on, for an offset from the middle seen in direction d."""
    n = math.hypot(*v) or 1
    a, s = (v[0] * d[0] + v[1] * d[1]) / n, (v[0] * -d[1] + v[1] * d[0]) / n
    return " ".join(x for x in ("back" if a > .4 else "front" if a < -.4 else "", "left" if s > .4 else "right" if s < -.4 else "") if x)


def falls(down, d):
    """Which way putts go, seen in direction d."""
    a, s = down[0] * d[0] + down[1] * d[1], down[0] * -d[1] + down[1] * d[0]
    return [w for w, yes in (("toward you", a < -.38), ("away from you", a > .38), ("to the left", s > .38), ("to the right", s < -.38)) if yes]


def field(course, ring, step=0.5):
    """Slopes of a green in percent on a fine grid, from the smoothed laser heights."""
    b = box(ring, 6)
    xs, ys = np.arange(b[0], b[2], step), np.arange(b[1], b[3], step)
    x, y = np.meshgrid(xs, ys)
    z = blur(course.grids["heights"].at(*mercator(course.plane, x, y)).astype(float), 1.6 / step)
    gy, gx = np.gradient(z, step)
    slope = np.hypot(gx, gy) * 100
    mask = np.array([[inside((a, c), ring) for a in xs] for c in ys])
    use = mask & (blur(mask.astype(float), 1.5 / step) > .8)
    if use.sum() < 40:
        use = mask
    if use.sum() < 40 or np.median(slope[use]) > 14:
        return None  # a tree or a building in the survey, not a green
    down = (-gx[use].mean(), -gy[use].mean())
    size = math.hypot(*down) or 1e-9
    zz = np.where(use, z, np.nan)
    hi, lo = (np.unravel_index(f(zz), z.shape) for f in (np.nanargmax, np.nanargmin))
    return {"tilt": round(float(np.mean(slope[use])), 1), "overall": round(size * 100, 1), "down": (down[0] / size, down[1] / size),
            "high": (float(xs[hi[1]]), float(ys[hi[0]])), "low": (float(xs[lo[1]]), float(ys[lo[0]])),
            "drop": round(float(np.nanmax(zz) - np.nanmin(zz)) / .3048, 1), "grid": {"xs": xs, "ys": ys, "gx": gx, "gy": gy, "slope": slope}}


def blur(a, sigma):
    """Gaussian blur that keeps the size."""
    r = max(1, int(sigma * 3))
    k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        p = np.pad(a, [(r, r) if i == axis else (0, 0) for i in (0, 1)], mode="edge")
        a = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), axis, p)
    return a


# Wind and strokes

def windows(book, weather):
    """The average wind in the first and in the second half of the round."""
    if not weather:
        return []
    if book.get("tee_time"):
        start = clock(book["tee_time"])
        spans = [(start, start + 2.25), (start + 2.25, start + 4.5)]
    else:
        spans = [(8, 12), (13, 16)]
    out = []
    for a, b in spans:
        hours = [h for h in weather["hours"] if a - .5 <= h["hour"] <= b] or weather["hours"][-1:]
        x, y = (sum(h["wind"] * f(math.radians(h["from"] + 180)) for h in hours) for f in (math.sin, math.cos))
        out.append({"from": a, "until": b, "to": math.degrees(math.atan2(x, y)) % 360, "speed": sum(h["wind"] for h in hours) / len(hours)})
    return out


def clock(text):
    """'8:30' as 8.5"""
    hour, _, minute = str(text).partition(":")
    return int(hour) + int((minute or "0")[:2]) / 60


def wind_words(blows_to, d, speed, calm):
    """What a wind does to a shot in direction d. blows_to is a compass bearing."""
    if speed < calm:
        return ["calm"]
    r = math.radians(blows_to - bearing(d))
    a, s = math.cos(r), math.sin(r)
    return [w for w, yes in (("helps", a > .38), ("into you", a < -.38), ("pushes right", s > .38), ("pushes left", s < -.38)) if yes]


def course_handicap(index, tee, par):
    """World Handicap System: index x slope / 113 + (rating - par)."""
    if index is None or not tee or not tee.get("slope") or not tee.get("rating"):
        return None
    return math.floor(index * tee["slope"] / 113 + tee["rating"] - par + .5)


def gets(handicap, hcp, holes=18):
    """Strokes a player gets on a hole. Negative when a plus player gives one back."""
    if handicap is None or not hcp:
        return None
    if handicap < 0:
        return -1 if hcp > holes + handicap else 0
    return handicap // holes + (1 if handicap % holes >= hcp else 0)


# One hole

def hole(course, n, weather=None):
    """Everything about one hole."""
    h = course.holes[n]
    words = course.book.get("holes", {}).get(str(n), {})
    tees = tee_spots(course, h, words.get("yards") or {})
    main = course.main if course.main in tees else next(iter(tees))
    wanted = words.get("shots") or {}
    wanted = {main: wanted} if isinstance(wanted, list) else wanted
    mid = tuple(h["mid"])
    plans = {}
    if course.clubs:
        plans[main] = shots(course, h, tees[main], words, wanted.get(main))
        for t in tees:
            if t != main:
                plans[t] = shots(course, h, tees[t], words, wanted.get(t), plans[main][:-1])
    else:
        for t, p in tees.items():
            plans[t] = [{"club": "", "from": p, "to": mid, "real": round(dist(p, mid) / course.u), "plays": round(plays_like(course, p, mid)), "last": True, "short": par_of(course, h) == 3}]
    way = route(h, tees[main])
    d = unit(tees[main], mid)
    out = {"n": n, "par": par_of(course, h), "hcp": words.get("hcp") or h.get("hcp"), "tees": tees, "main": main, "plans": plans, "way": way,
           "mid": mid, "ring": [tuple(p) for p in h["green"]], "words": words, "map_length": round(path_length(way) / course.u),
           "green": green_facts(course, h, plans[main][-1]["from"]), "hazards": hazards(course, h, tees[main], plans[main][0]), "bend": 0}
    calm = 4 if course.units == "yd" else 6
    out["wind"] = [{**w, "words": wind_words(w["to"], d, w["speed"], calm), "turn": (w["to"] - bearing(d)) % 360} for w in windows(course.book, weather)]
    if len(way) > 2 and out["par"] > 3:
        bend = (bearing(unit(way[-2], way[-1])) - bearing(unit(way[0], way[1])) + 180) % 360 - 180
        out["bend"] = round(bend) if abs(bend) > 12 else 0
    return out
