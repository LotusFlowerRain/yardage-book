"""Drawing on paper: a page measured in millimetres from its top left corner, text
that wraps, **bold** words, and the small signs used all over the book."""
import io
import math
import os
import re

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

MM = 72 / 25.4
PT = 25.4 / 72
GREEN, RED, GOLD, INK, GREY, BLUE, OK = "#12372a", "#b3262b", "#f8efd3", "#1b2420", "#4a574f", "#1f5e80", "#2e7d4f"
LINE = "#b9c4b4"
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "fonts")
FILES = {"r": "Sans-Regular", "m": "Sans-Medium", "s": "Sans-SemiBold", "b": "Sans-Bold", "h": "Serif", "i": "SerifItalic", "c": "Caps"}
# Fonts for names and notes in scripts that the book fonts do not have, such as Chinese, Korean, Greek or Thai.
SYSTEM = [
    "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/LeelawUI.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf", "/System/Library/Fonts/STHeiti Medium.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
_spare = {}


def load_fonts(extra=None):
    for name, file in FILES.items():
        path = os.path.join(FONTS, file + ".ttf")
        if os.name == "nt":  # skills sit deep in folders, and Windows stops at 260 characters without this
            path = "\\\\?\\" + path
        with open(path, "rb") as f:
            pdfmetrics.registerFont(TTFont(name, io.BytesIO(f.read())))
    if extra:
        if not os.path.exists(extra):
            raise SystemExit(f"The font {extra} in book.json does not exist.")
        SYSTEM.insert(0, extra)


def has(font, ch):
    return ord(ch) in pdfmetrics.getFont(font).face.charToGlyph


def font_for(ch, font):
    """The font itself, or a font of this computer that knows the character."""
    if ch in "▸ \u00a0" or has(font, ch):
        return font
    if ch not in _spare:
        for k, path in enumerate(SYSTEM):
            if not os.path.exists(path):
                continue
            name = f"x{k}"
            try:
                pdfmetrics.getFont(name)
            except KeyError:
                try:
                    pdfmetrics.registerFont(TTFont(name, path))
                except Exception:
                    continue
            if has(name, ch):
                _spare[ch] = name
                break
        else:
            raise SystemExit(f"No font has the character '{ch}'. Put a .ttf file that has it in book.json as \"font\": \"path\".")
    return _spare[ch]


def runs(text, font):
    """Pieces of text with one font each."""
    out = []
    for ch in str(text).replace("\u00a0", " "):
        f = "▸" if ch == "▸" else font_for(ch, font)
        if out and out[-1][1] == f and f != "▸":
            out[-1][0] += ch
        else:
            out.append([ch, f])
    return out


def width(text, font, size):
    """Width in millimetres."""
    return sum(size * .5 if f == "▸" else pdfmetrics.stringWidth(t, f, size) for t, f in runs(text, font)) * PT


def cjk(ch):
    return "\u2e80" <= ch <= "\u9fff" or "\uac00" <= ch <= "\ud7af" or "\uff00" <= ch <= "\uffef" or "\u3000" <= ch <= "\u30ff"


def wrap(text, w, size, font="m", bold="b"):
    """Lines of (text, font) pieces that fit in w millimetres."""
    words = []
    for k, part in enumerate(re.split(r"\*\*", str(text))):
        f = bold if k % 2 else font
        for token in re.findall(r"\n|[ \t]+|[\u2e80-\u9fff\uac00-\ud7af\uff00-\uffef]|[^\s\u2e80-\u9fff\uac00-\ud7af\uff00-\uffef]+", part):
            words.append((token, f))
    # Words that touch, such as "**10** yd," stay together, except in scripts without spaces.
    groups = []
    for token, f in words:
        glue = groups and token.strip() and groups[-1][-1][0].strip() and not cjk(token[0])
        if glue:
            groups[-1].append((token, f))
        elif groups and token in "，。！？、：；）" and groups[-1][-1][0].strip():
            groups[-1].append((token, f))
        else:
            groups.append([(token, f)])
    lines, line, used = [], [], 0.0
    for g in groups:
        if g[0][0] == "\n":
            lines.append(line)
            line, used = [], 0.0
            continue
        size_g = sum(width(t, f, size) for t, f in g)
        blank = not g[0][0].strip()
        if used + size_g > w + .01 and line and not blank:
            lines.append(line)
            line, used = [], 0.0
        if blank and not line:
            continue
        line += g
        used += size_g
    if line:
        lines.append(line)
    return [[(t, f) for t, f in ln] for ln in lines] or [[]]


class Ink:
    """A canvas with its origin at the top left of one book page, y going down, in millimetres."""

    def __init__(self, canvas, x, y_top, w, h):
        self.c, self.x0, self.y0, self.w, self.h = canvas, x, y_top, w, h
        self.low = 0.0  # the lowest text so far, to notice a page that is too full

    def X(self, x):
        return (self.x0 + x) * MM

    def Y(self, y):
        return (self.y0 - y) * MM

    def rect(self, x, y, w, h, fill=None, line=None, lw=.18, r=0):
        c = self.c
        if fill:
            c.setFillColor(HexColor(fill))
        if line:
            c.setStrokeColor(HexColor(line))
            c.setLineWidth(lw * MM)
        a = (self.X(x), self.Y(y + h), w * MM, h * MM)
        if r:
            c.roundRect(*a, r * MM, stroke=bool(line), fill=bool(fill))
        else:
            c.rect(*a, stroke=bool(line), fill=bool(fill))

    def line(self, pts, color=INK, lw=.18, dash=None, cap=1):
        c = self.c
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(lw * MM)
        c.setLineCap(cap)
        c.setLineJoin(1)
        c.setDash(*([v * MM for v in dash], 0) if dash else ())
        p = c.beginPath()
        p.moveTo(self.X(pts[0][0]), self.Y(pts[0][1]))
        for q in pts[1:]:
            p.lineTo(self.X(q[0]), self.Y(q[1]))
        c.drawPath(p, stroke=1, fill=0)
        c.setDash()

    def shape(self, pts, fill=None, line=None, lw=.18, alpha=None, clip=False):
        c = self.c
        p = c.beginPath()
        p.moveTo(self.X(pts[0][0]), self.Y(pts[0][1]))
        for q in pts[1:]:
            p.lineTo(self.X(q[0]), self.Y(q[1]))
        p.close()
        if clip:
            c.clipPath(p, stroke=0, fill=0)
            return
        if fill:
            c.setFillColor(HexColor(fill))
        if line:
            c.setStrokeColor(HexColor(line))
            c.setLineWidth(lw * MM)
            c.setLineJoin(1)
        if alpha is not None:
            c.setFillAlpha(alpha)
        c.drawPath(p, stroke=bool(line), fill=bool(fill))
        if alpha is not None:
            c.setFillAlpha(1)

    def dot(self, x, y, r, fill=None, line=None, lw=.18, dash=None):
        c = self.c
        if fill:
            c.setFillColor(HexColor(fill))
        if line:
            c.setStrokeColor(HexColor(line))
            c.setLineWidth(lw * MM)
            if dash:
                c.setDash([v * MM for v in dash], 0)
        c.circle(self.X(x), self.Y(y), r * MM, stroke=bool(line), fill=bool(fill))
        c.setDash()

    def oval(self, x, y, rx, ry, fill, line=None, lw=.18):
        self.c.setFillColor(HexColor(fill))
        if line:
            self.c.setStrokeColor(HexColor(line))
            self.c.setLineWidth(lw * MM)
        self.c.ellipse(self.X(x - rx), self.Y(y + ry), self.X(x + rx), self.Y(y - ry), stroke=bool(line), fill=1)

    def image(self, path, x, y, w, h, r=0):
        c = self.c
        c.saveState()
        if r:
            p = c.beginPath()
            p.roundRect(self.X(x), self.Y(y + h), w * MM, h * MM, r * MM)
            c.clipPath(p, stroke=0, fill=0)
        c.drawImage(path, self.X(x), self.Y(y + h), w * MM, h * MM, mask="auto" if path.endswith(".png") else None)
        c.restoreState()

    # Text. y is the baseline.

    def text(self, x, y, text, size, font="m", color=INK, align="left", space=0):
        """One line of text. Returns where it ends."""
        c = self.c
        w = width(text, font, size) + space * PT * max(0, len(str(text)) - 1)
        x -= {"left": 0, "right": w, "center": w / 2}[align]
        c.setFillColor(HexColor(color))
        for t, f in runs(text, font):
            if f == "▸":
                h = size * PT * .42
                self.shape([(x + h * .22, y - h * 1.12), (x + h * 1.02, y - h * .62), (x + h * .22, y - h * .12)], fill=color)
                x += size * .5 * PT
                continue
            o = c.beginText(self.X(x), self.Y(y))
            o.setFont(f, size)
            o.setCharSpace(space)
            o.textOut(t)
            c.drawText(o)
            x += pdfmetrics.stringWidth(t, f, size) * PT + space * PT * len(t)
        if text and y > self.low:
            self.low = y
        return x

    def outlined(self, x, y, text, size, font, color, edge):
        """Text with a soft dark edge, to stand on a photo. x is the middle."""
        c = self.c
        x -= width(text, font, size) / 2
        for mode, alpha in ((1, .75), (0, 1)):
            at = x
            c.setFillColor(HexColor(color))
            c.setStrokeColor(HexColor(edge))
            c.setLineWidth(1.5)
            c.setLineJoin(1)
            c.setStrokeAlpha(alpha)
            for t, f in runs(text, font):
                o = c.beginText(self.X(at), self.Y(y))
                o.setFont(f, size)
                o.setTextRenderMode(mode)
                o.textOut(t)
                o.setTextRenderMode(0)
                c.drawText(o)
                at += pdfmetrics.stringWidth(t, f, size) * PT
        c.setStrokeAlpha(1)

    def para(self, x, y, w, text, size, lead, font="m", color=INK, bold="b", align="left", bold_color=None):
        """Wrapped text. y is the first baseline. Returns the baseline after the last line."""
        for line in wrap(text, w, size, font, bold):
            at = x
            if align != "left":
                full = sum(width(t, f, size) for t, f in line)
                at = x + (w - full) / (2 if align == "center" else 1)
            for t, f in line:
                at = self.text(at, y, t, size, f, bold_color if bold_color and f == bold else color)
            y += lead
        return y

    def bullets(self, x, y, w, items, size=8.8, lead=3.75, gap=1.0, color=INK):
        for item in items:
            self.dot(x + .75, y - size * PT * .3, .62, fill=RED)
            y = self.para(x + 3.5, y, w - 3.5, item, size, lead, color=color) + gap
        return y

    def tag(self, x, y, text, fill, color="#ffffff", size=7.2, align="center", pad=1.1, h=3.7, font="b"):
        """A small coloured label around its middle point. Returns its box."""
        w = width(text, font, size) + 2 * pad
        left = x - {"center": w / 2, "left": 0, "right": w}[align]
        self.rect(left, y - h / 2, w, h, fill=fill, r=.55)
        self.text(left + w / 2, y + size * PT * .345, text, size, font, color, "center")
        return left, y - h / 2, w, h

    def arrow(self, x, y, angle, length, color=GREEN, lw=.42, head=1.5):
        """An arrow around its middle point. angle 0 points up, 90 to the right."""
        a = math.radians(angle)
        dx, dy = math.sin(a), -math.cos(a)
        tip = (x + dx * length / 2, y + dy * length / 2)
        tail = (x - dx * length / 2, y - dy * length / 2)
        neck = (tip[0] - dx * head * .8, tip[1] - dy * head * .8)
        self.line([tail, neck], color, lw, cap=0)
        self.shape([tip, (tip[0] - dx * head - dy * head * .42, tip[1] - dy * head + dx * head * .42),
                    (tip[0] - dx * head + dy * head * .42, tip[1] - dy * head - dx * head * .42)], fill=color)


class Places:
    """Finds free spots for labels, so that they do not cover each other or the green."""

    def __init__(self, x, y, w, h):
        self.area, self.taken = (x, y, w, h), []

    def block(self, x, y, w, h, weight=1.0):
        self.taken.append((x, y, w, h, weight))

    def block_line(self, a, b, weight=1.1, size=1.6):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 1.5))
        for i in range(n + 1):
            self.block(a[0] + (b[0] - a[0]) * i / n - size / 2, a[1] + (b[1] - a[1]) * i / n - size / 2, size, size, weight)

    def cost(self, x, y, w, h):
        ax, ay, aw, ah = self.area
        out = max(0, ax + .8 - x) + max(0, x + w - ax - aw + .8) + max(0, ay + .8 - y) + max(0, y + h - ay - ah + .8)
        total = out * 40
        for bx, by, bw, bh, weight in self.taken:
            ox, oy = min(x + w, bx + bw) - max(x, bx), min(y + h, by + bh) - max(y, by)
            if ox > 0 and oy > 0:
                total += ox * oy * weight
        return total

    def put(self, w, h, spots):
        """The best of some middle points for a box. Earlier spots win when they are as free."""
        best = min(range(len(spots)), key=lambda i: self.cost(spots[i][0] - w / 2, spots[i][1] - h / 2, w, h) + i * .12)
        x, y = spots[best]
        ax, ay, aw, ah = self.area
        x = max(ax + w / 2 + .8, min(ax + aw - w / 2 - .8, x))
        y = max(ay + h / 2 + .8, min(ay + ah - h / 2 - .8, y))
        self.block(x - w / 2 - .3, y - h / 2 - .3, w + .6, h + .6)
        return x, y
