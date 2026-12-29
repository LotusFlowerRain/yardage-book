"""The pictures under the lines and labels: aerial or drawn holes, the whole course, and the cover."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .fetch import mercator
from .geo import along, box, dist, path_length, to_line, unit

COLORS = {
    "rough": "#cfdfb6", "range": "#c3d8a6", "fairway": "#a5cc80", "tee": "#94c277", "green": "#86cf7c", "bunker": "#f3e6c1", "sand": "#efe2bf",
    "water": "#9cc8de", "trees": "#86ad7b", "scrub": "#b9cc98", "building": "#cdc4b4", "sea": "#8dbad3", "path": "#efeadb",
}
NIGHT = {"rough": "#143a2c", "fairway": "#2c6b4a", "green": "#d9bf73", "bunker": "#e9dcb4", "sand": "#24513c", "water": "#0f2733", "sea": "#0c2430",
         "tee": "#2c6b4a", "trees": "#123427"}
ORDER = ["range", "sand", "scrub", "trees", "water", "fairway", "tee", "green", "bunker", "building"]


class View:
    """A window on the course: what is in the middle, which way is up, and the scale."""

    def __init__(self, centre, up, scale, w, h):
        self.c, self.up, self.k, self.w, self.h = centre, up, scale, w, h
        self.right = (up[1], -up[0])

    def to(self, p):
        """Millimetres from the left and from the top of the window."""
        x, y = p[0] - self.c[0], p[1] - self.c[1]
        return (self.w / 2 + (x * self.right[0] + y * self.right[1]) * self.k, self.h / 2 - (x * self.up[0] + y * self.up[1]) * self.k)

    def back(self, x, y):
        """The place on the course under a point of the window. Works for arrays."""
        a, b = (x - self.w / 2) / self.k, (self.h / 2 - y) / self.k
        return self.c[0] + a * self.right[0] + b * self.up[0], self.c[1] + a * self.right[1] + b * self.up[1]

    def pixels(self, dpi):
        w, h = round(self.w / 25.4 * dpi), round(self.h / 25.4 * dpi)
        x, y = np.meshgrid((np.arange(w) + .5) * self.w / w, (np.arange(h) + .5) * self.h / h)
        return self.back(x, y)


def fit(points, up, w, h, pad=(4, 4, 4, 4), most=None, at_least=0.0):
    """The largest window with this side up that shows all points. pad is left, top, right, bottom in mm."""
    right = (up[1], -up[0])
    xs = [p[0] * right[0] + p[1] * right[1] for p in points]
    ys = [p[0] * up[0] + p[1] * up[1] for p in points]
    k = min((w - pad[0] - pad[2]) / max(max(xs) - min(xs), 1), (h - pad[1] - pad[3]) / max(max(ys) - min(ys), at_least, 1))
    if most:
        k = min(k, most)
    a = (min(xs) + max(xs)) / 2 - (pad[0] - pad[2]) / 2 / k
    b = (min(ys) + max(ys)) / 2 + (pad[1] - pad[3]) / 2 / k
    return View((a * right[0] + b * up[0], a * right[1] + b * up[1]), up, k, w, h)


def smooth(ring, steps=5):
    """A soft outline through the points of a shape (centripetal Catmull-Rom)."""
    pts = [p for i, p in enumerate(ring) if dist(p, ring[i - 1]) > .4]
    n = len(pts)
    if n < 5:
        return list(ring)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        t1 = max(dist(p0, p1), 1e-6) ** .5
        t2 = t1 + max(dist(p1, p2), 1e-6) ** .5
        t3 = t2 + max(dist(p2, p3), 1e-6) ** .5
        for s in range(steps):
            t = t1 + (t2 - t1) * s / steps
            mix = lambda a, b, ta, tb: tuple((tb - t) / (tb - ta) * u + (t - ta) / (tb - ta) * v for u, v in zip(a, b))
            a1, a2, a3 = mix(p0, p1, 0, t1), mix(p1, p2, t1, t2), mix(p2, p3, t2, t3)
            out.append(mix(mix(a1, a2, 0, t2), mix(a2, a3, t1, t3), t1, t2))
    return out


def rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def sea_on(course, x, y):
    """How much sea is at each pixel, 0 to 1."""
    s = course.grids.get("sea")
    if s is None:
        return None
    a, x0, y1, step = s
    c, r = np.clip((x - x0) / step, 0, a.shape[1] - 1.01), np.clip((y1 - y) / step, 0, a.shape[0] - 1.01)
    c0, r0 = c.astype(int), r.astype(int)
    fc, fr = c - c0, r - r0
    v = (a[r0, c0] * (1 - fc) + a[r0, c0 + 1] * fc) * (1 - fr) + (a[r0 + 1, c0] * (1 - fc) + a[r0 + 1, c0 + 1] * fc) * fr
    return np.clip((v / 255 - .35) / .3, 0, 1)


def drawn(course, view, dpi=300, colors=COLORS, kinds=ORDER, shade=True):
    """A map drawn from the shapes, for places without a free aerial photo."""
    big = 2
    w, h = round(view.w / 25.4 * dpi), round(view.h / 25.4 * dpi)
    im = Image.new("RGB", (w * big, h * big), colors["rough"])
    d = ImageDraw.Draw(im)
    f = w * big / view.w
    to = lambda p: tuple(v * f for v in view.to(p))
    reach = math.hypot(view.w, view.h) / 2 / view.k
    b = (view.c[0] - reach, view.c[1] - reach, view.c[0] + reach, view.c[1] + reach)
    shown = [s for s in course.shapes if not (s["box"][0] > b[2] or s["box"][2] < b[0] or s["box"][1] > b[3] or s["box"][3] < b[1])]
    if colors is COLORS:
        for s in shown:
            if s["kind"] == "treeline":
                line = s["pts"]
                for m in np.arange(0, path_length(line), 7):
                    q = to(along(line, m))
                    r = 4.2 * view.k * f
                    d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=colors["trees"])
    for kind in kinds:
        if kind not in colors:
            continue
        for s in shown:
            if s["kind"] == kind:
                pts = s["pts"] if kind in ("building", "tee") else smooth(s["pts"])
                d.polygon([to(p) for p in pts], fill=colors[kind], outline="#cdb57c" if kind == "bunker" and colors is COLORS else None)
        if kind == "water":
            for s in shown:
                if s["kind"] == "stream":
                    d.line([to(p) for p in s["pts"]], fill=colors["water"], width=max(3, round(2.4 * view.k * f)), joint="curve")
    if colors is COLORS:
        for s in shown:
            if s["kind"] == "path":
                d.line([to(p) for p in s["pts"]], fill=colors["path"], width=max(2, round(2.2 * view.k * f)), joint="curve")
    im = im.resize((w, h), Image.LANCZOS)
    x, y = view.pixels(dpi)
    a = np.asarray(im).astype(np.float32)
    sea = sea_on(course, x, y)
    if sea is not None:
        a = a * (1 - sea[..., None]) + np.array(rgb(colors["sea"]), np.float32) * sea[..., None]
    if shade and course.fine and course.grids.get("heights") is not None:
        z = course.grids["heights"].at(*mercator(course.plane, x, y))
        gy, gx = np.gradient(z)
        light = np.clip((gx + gy) / (view.w / view.k / w), -1, 1)
        a = a * (1 - .16 * light[..., None])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def aerial(course, view, dpi=300):
    """The aerial photo, turned and cut to the window, a little brighter for print."""
    x, y = view.pixels(dpi)
    g = course.grids["photo"]
    mx, my = mercator(course.plane, x, y)
    a = g.at(mx, my).astype(np.float32)
    col, row = (mx - g.west) / g.px, (g.north - my) / g.px
    outside = (col < 0) | (row < 0) | (col > g.data.shape[1]) | (row > g.data.shape[0])
    grey = a.mean(axis=2, keepdims=True)
    a = np.clip(grey + (a - grey) * 1.22, 0, 255)
    a = np.clip(((a / 255) ** .78) * 262, 0, 255)
    a[outside] = (222, 230, 214)
    return a, x, y


def shape_mask(view, size, polygons=(), lines=(), dots=()):
    """White where the shapes are. lines come with a width and dots with a radius, both in metres."""
    im = Image.new("L", size, 0)
    d = ImageDraw.Draw(im)
    f = size[0] / view.w
    to = lambda p: tuple(v * f for v in view.to(p))
    for p in polygons:
        if len(p) > 2:
            d.polygon([to(q) for q in p], fill=255)
    for line, width in lines:
        d.line([to(q) for q in line], fill=255, width=max(1, round(width * view.k * f)), joint="curve")
    for p, radius in dots:
        q, r = to(p), radius * view.k * f
        d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=255)
    return im


def hole_picture(course, view, hole, dpi=300):
    """One hole from above. The hole is clear and everything around it is pale, so that the labels can be read."""
    way = hole["way"]
    lane = [s["pts"] for s in course.around(("fairway",), way, 5) if min(to_line(p, way)[0] for p in s["pts"]) < 14
            or any(to_line(along(way, m), s["pts"] + s["pts"][:1])[0] < 8 for m in np.arange(0, path_length(way), 25))]
    if course.grids.get("photo") is not None and course.book.get("map") != "drawn":
        a, x, y = aerial(course, view, dpi)
        size = (a.shape[1], a.shape[0])
        soft = 1.2 * size[0] / view.w * view.k
        for polygons, color, much in (([smooth(p) for p in lane], (118, 190, 92), .16),
                                      ([smooth(s["pts"]) for s in course.around(("bunker",), way, 90)], (250, 243, 222), .62)):
            m = np.asarray(shape_mask(view, size, polygons).filter(ImageFilter.GaussianBlur(max(1, soft))), np.float32)[..., None] / 255 * much
            a = a * (1 - m) + np.array(color, np.float32) * m
        pale = .5
    else:
        im = drawn(course, view, dpi)
        a, size, pale = np.asarray(im, np.float32), im.size, .38
    clear = shape_mask(view, size, lane, [(way, 46)], [(hole["mid"], 34), *((p, 16) for p in hole["tees"].values())])
    clear = np.asarray(clear.filter(ImageFilter.GaussianBlur(9 * view.k * size[0] / view.w)), np.float32)[..., None] / 255
    clear = np.clip(clear * 1.25, 0, 1)
    fog = a * (1 - pale) + np.array((240, 243, 237), np.float32) * pale
    a = a * clear + fog * (1 - clear)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def slopes_picture(green, view, dpi=300):
    """Pale, yellow and orange: calm, medium and steep."""
    g = green["grid"]
    x, y = view.pixels(dpi)
    c = np.clip((x - g["xs"][0]) / (g["xs"][1] - g["xs"][0]), 0, len(g["xs"]) - 1.01)
    r = np.clip((y - g["ys"][0]) / (g["ys"][1] - g["ys"][0]), 0, len(g["ys"]) - 1.01)
    c0, r0 = c.astype(int), r.astype(int)
    fc, fr = c - c0, r - r0
    s = g["slope"]
    v = (s[r0, c0] * (1 - fc) + s[r0, c0 + 1] * fc) * (1 - fr) + (s[r0 + 1, c0] * (1 - fc) + s[r0 + 1, c0 + 1] * fc) * fr
    calm, mid, steep = (np.array(rgb(q), np.float32) for q in SLOPE_COLORS)
    step = lambda edge: np.clip((v - edge) / .06, 0, 1)[..., None]
    a = calm * (1 - step(2)) + mid * step(2)
    a = a * (1 - step(4)) + steep * step(4)
    return Image.fromarray(a.astype(np.uint8))


SLOPE_COLORS = ("#e9f5dc", "#fbe08a", "#f4a07a")


def course_view(course, w, h, pad=8):
    """The whole course with its long side up. Returns the window."""
    pts = [tuple(p) for hole in course.holes.values() for p in [*hole["line"], *hole["green"]]]
    b = box(pts)
    ups = [(0, 1)] if (b[3] - b[1]) / (b[2] - b[0]) > .95 * min(1.2, h / w) else [(-1, 0), (1, 0)]
    return max((fit(pts, up, w, h, (pad,) * 4) for up in ups), key=lambda v: v.k)


def course_picture(course, view, dpi=300):
    if course.grids.get("photo") is not None and course.book.get("map") != "drawn":
        a, _, _ = aerial(course, view, dpi)
        return Image.fromarray(a.astype(np.uint8))
    return drawn(course, view, dpi)


def night_picture(course, view, dpi=300):
    """The course in gold and dark green, for the covers."""
    return drawn(course, view, dpi, NIGHT, ["sand", "trees", "water", "fairway", "tee", "green", "bunker"], shade=False)


def cover_picture(course, w, h, photo=None, dpi=300):
    """A full page picture that light text can stand on: the player's own photo, the
    aerial photo in dark green, or the course as a night map."""
    size = (round(w / 25.4 * dpi), round(h / 25.4 * dpi))
    if photo:
        return hero_picture(photo, size)
    if course.grids.get("photo") is not None and course.book.get("map") != "drawn":
        hole = course.holes.get(course.book.get("cover", {}).get("hole")) or prettiest(course)
        line = [tuple(p) for p in hole["line"]]
        view = View(along(line, path_length(line) * .55), unit(line[0], line[-1]), h * .62 / max(path_length(line), 330), w, h)
        a, _, _ = aerial(course, view, dpi)
        light = (a @ np.array([.3, .59, .11], np.float32))[..., None] / 255
        duo = np.array(rgb("#0f3225"), np.float32) * (1 - light) + np.array(rgb("#cfe0c0"), np.float32) * light
        a = a * .62 + duo * .38
        top, low, much = .66, .74, 1
    else:
        v = course_view(course, w, h * .5, 7)
        view = View((v.c[0] + v.up[0] * h * .1 / v.k, v.c[1] + v.up[1] * h * .1 / v.k), v.up, v.k, w, h)  # below the title
        a = np.asarray(night_picture(course, view, dpi).resize(size), np.float32)
        top, low, much = .8, .55, 1
    t = np.linspace(0, 1, a.shape[0])[:, None, None]
    veil = np.clip(np.maximum(top * (1 - t / .58), low * (t - .66) / .3), 0, 1) + .1
    a = a * much
    a = a * (1 - np.clip(veil, 0, .9)) + np.array(rgb("#12372a"), np.float32) * np.clip(veil, 0, .9)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


HERO = .56  # the part of the cover that the photo fills, from the top


def hero_picture(photo, size, focus=.5):
    """A photo across the top of the cover that fades into the dark green below, where
    the name of the course stands."""
    pw, ph = size[0], round(size[1] * HERO)
    im = Image.open(photo).convert("RGB")
    k = max(pw / im.width, ph / im.height)
    im = im.resize((math.ceil(im.width * k), math.ceil(im.height * k)), Image.LANCZOS)
    x = round((im.width - pw) * focus)
    y = (im.height - ph) // 2
    top = np.asarray(im.crop((x, y, x + pw, y + ph)), np.float32)
    green = np.array(rgb("#12372a"), np.float32)
    t = np.linspace(0, 1, ph)[:, None, None]
    fade = np.clip((t - .5) / .5, 0, 1) ** 1.2 + np.clip(1 - t / .14, 0, 1) * .35  # dark at the very top for the staple strip
    top = top * (1 - fade) + green * fade
    a = np.empty((size[1], size[0], 3), np.float32)
    a[:] = green
    a[:ph] = top
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def stamp(path, color="#f4ecd8", out=None):
    """A logo in one light color, as if it were pressed into the cover. Dark or white
    backgrounds become see-through, so a JPEG works as well as a PNG."""
    im = Image.open(path)
    im.load()
    if im.mode in ("P", "LA") or "transparency" in im.info:
        im = im.convert("RGBA")
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    alpha = a[..., 3]
    light = a[..., :3] @ np.array([.3, .59, .11], np.float32)
    ink = light[alpha > .5]
    if len(ink) and (ink < .55).mean() < .03 and alpha.min() < .5:  # a light logo made for dark backgrounds
        pass
    else:  # dark parts become the light stamp, white parts become see-through
        dark = np.percentile(ink, 5) if len(ink) else 0
        alpha = alpha * np.clip((.9 - light) / max(.2, .9 - dark) * 1.15, 0, 1)
    ys, xs = np.nonzero(alpha > .05)
    if len(xs):
        alpha = alpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    c = np.array(rgb(color), np.float32)
    rgba = np.dstack([np.broadcast_to(c, alpha.shape + (3,)), alpha * 255])
    img = Image.fromarray(rgba.astype(np.uint8), "RGBA")
    if out:
        img.save(out)
    return img


def prettiest(course):
    """The hole with the most water and sand around it."""
    def score(h):
        line = [tuple(p) for p in h["line"]]
        n = sum(1 for _ in course.around(("bunker",), line, 30)) + 6 * sum(1 for _ in course.around(("water",), line, 30))
        for m in np.arange(0, path_length(line), 20):
            p = along(line, m)
            n += sum(2 for a in range(0, 360, 45) if course.in_sea((p[0] + 60 * math.cos(math.radians(a)), p[1] + 60 * math.sin(math.radians(a)))))
        return n
    return max(course.holes.values(), key=score)
