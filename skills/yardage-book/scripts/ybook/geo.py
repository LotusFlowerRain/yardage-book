"""Flat map geometry. Everything on a course is measured in metres on a plane
around the course, x to the east and y to the north."""
import math

YARD = 0.9144
MERC = 6378137.0


class Plane:
    """A flat plane around one point. Good to a few centimetres over a golf course."""

    def __init__(self, lon, lat):
        self.lon, self.lat = lon, lat
        s = math.sin(math.radians(lat))
        e2 = 0.00669437999014
        w = math.sqrt(1 - e2 * s * s)
        self.kx = math.radians(1) * 6378137.0 / w * math.cos(math.radians(lat))
        self.ky = math.radians(1) * 6378137.0 * (1 - e2) / w ** 3

    def xy(self, lon, lat):
        return ((lon - self.lon) * self.kx, (lat - self.lat) * self.ky)

    def lonlat(self, x, y):
        return (self.lon + x / self.kx, self.lat + y / self.ky)


def merc(lon, lat):
    """Web Mercator, the grid that map servers use."""
    return (MERC * math.radians(lon), MERC * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def unit(a, b):
    d = dist(a, b) or 1.0
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def add(p, d, k=1.0):
    return (p[0] + d[0] * k, p[1] + d[1] * k)


def left_of(d):
    return (-d[1], d[0])


def path_length(line):
    return sum(dist(a, b) for a, b in zip(line, line[1:]))


def along(line, metres):
    """The point this far along a line. Runs on straight before the start and past the end."""
    if metres <= 0:
        return add(line[0], unit(line[0], line[1]), metres)
    for a, b in zip(line, line[1:]):
        d = dist(a, b)
        if metres <= d and d > 0:
            return add(a, unit(a, b), metres)
        metres -= d
    return add(line[-1], unit(line[-2], line[-1]), metres)


def to_segment(p, a, b):
    """Distance from a point to a segment, and how far along it the nearest point is, 0 to 1."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    q = dx * dx + dy * dy
    t = 0.0 if q == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / q))
    return dist(p, (a[0] + t * dx, a[1] + t * dy)), t


def to_line(p, line):
    """Distance from a point to a line, and how many metres along it the nearest point is."""
    best, at, done = float("inf"), 0.0, 0.0
    for a, b in zip(line, line[1:]):
        d, t = to_segment(p, a, b)
        length = dist(a, b)
        if d < best:
            best, at = d, done + t * length
        done += length
    return best, at


def inside(p, ring):
    x, y = p
    is_in = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            is_in = not is_in
        j = i
    return is_in


def to_ring(p, ring):
    """Distance to a shape. Zero inside it."""
    if inside(p, ring):
        return 0.0
    return to_line(p, list(ring) + [ring[0]])[0]


def area(ring):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, list(ring[1:]) + [ring[0]]))) / 2


def centroid(ring):
    s = cx = cy = 0.0
    ox, oy = ring[0]
    for a, b in zip(ring, list(ring[1:]) + [ring[0]]):
        ax, ay, bx, by = a[0] - ox, a[1] - oy, b[0] - ox, b[1] - oy
        c = ax * by - bx * ay
        s += c
        cx += (ax + bx) * c
        cy += (ay + by) * c
    if abs(s) < 1e-9:
        return (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
    return (ox + cx / (3 * s), oy + cy / (3 * s))


def cuts(p, d, ring):
    """Where the endless line through p in direction d crosses a shape, in metres from p, sorted."""
    n = left_of(d)
    out = []
    for a, b in zip(ring, list(ring[1:]) + [ring[0]]):
        sa = (a[0] - p[0]) * n[0] + (a[1] - p[1]) * n[1]
        sb = (b[0] - p[0]) * n[0] + (b[1] - p[1]) * n[1]
        if (sa > 0) != (sb > 0):
            t = sa / (sa - sb)
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            out.append((q[0] - p[0]) * d[0] + (q[1] - p[1]) * d[1])
    return sorted(out)


def bearing(d):
    """Compass degrees of a direction, 0 is north and 90 is east."""
    return math.degrees(math.atan2(d[0], d[1])) % 360


def turn(d, degrees):
    """Turn a direction clockwise."""
    r = -math.radians(degrees)
    return (d[0] * math.cos(r) - d[1] * math.sin(r), d[0] * math.sin(r) + d[1] * math.cos(r))


def box(points, pad=0.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
