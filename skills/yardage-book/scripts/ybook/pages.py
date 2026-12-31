"""The pages of the book. A front page has its staple strip at the top, a back page
at the bottom, because the book is stapled at the top edge and flips up."""
import math
import os
from datetime import date

from . import maps, plan
from .geo import YARD, add, bearing, cuts, dist, inside, left_of, unit
from .ink import BLUE, GOLD, GREEN, GREY, INK, LINE, OK, PT, RED, Places, width, wrap

W, H = 95.0, 165.0
STRIP = 12.0
L, R = 5.9, 89.1

# Every fixed word in the book. "strings" in book.json replaces any of them, which is how a book gets another language.
TEXT = {
    "book": "YARDAGE BOOK", "par": "Par", "hcp": "HCP", "stroke": "You get a stroke", "strokes": "You get {n} strokes", "no_stroke": "No stroke", "give": "You give a stroke",
    "aim": "Aim", "ok": "OK miss", "never": "Never", "back": "Back edge", "middle": "Middle", "front": "Front edge", "putts": "Putts", "wind": "Wind today",
    "wind_blank": "Draw the wind", "north": "N", "score": "Score", "notes": "Notes", "high": "High", "low": "Low", "plays": "plays", "carry": "carry",
    "bunker": "bunker", "water": "water", "stream": "water", "calm": "calm", "helps": "helps", "into you": "into you", "pushes left": "pushes left", "pushes right": "pushes right",
    "toward you": "toward you", "away from you": "away from you", "to the left": "to the left", "to the right": "to the right", "falls": "Falls", "and": "and", "flat": "Nearly flat.",
    "no_survey": "No slope survey here. Draw your own arrows on the practice green speed.", "grid": "One square is 5 {unit}.",
    "how": "How to use this book", "how_sub": "Top page: the hole from above. Bottom page: what to do.",
    "how_line": "**White line:** your shots, from the {tee} tee. Land the ball on 1, then 2.",
    "how_circle": "**White circle:** {units} left to the middle of the green.",
    "how_red": "**Red tag:** {units} from the {tee} tee to reach it. \"Carry\" means {units} to fly over it.",
    "how_ok": "**Green spot:** the safe miss.",
    "how_plays": "**Real {units} ▸ plays like,** with the hill included. Pick the club for the second number.",
    "how_arrows": "**Green arrows:** the way a putt rolls. Bigger arrow, more break. The black triangle is where you come from.",
    "how_color": "**Green color:** pale is calm, yellow is medium, orange is steep. Avoid downhill putts on orange.",
    "how_edge": "**Front and back edge:** flag in front? Subtract up to this. Flag in back? Add.",
    "how_tee": "On every tee, 20 seconds",
    "how_steps": ["Find your tee color. Read the clubs, left to right.", "Look at Aim and Never. Forget the rest.", "Swing. Walk. Look around."],
    "brief": "Today's brief", "brief_sub": "{day}. Forecast from {read}. Up is north.", "brief_none": "No forecast yet. Look it up on the day and write it down.",
    "sky": "Sky", "temp": "Temp", "blows": "Wind blows", "from": "From, {speed}", "means": "What it means for your game", "bring": "Bring", "my_time": "My tee time", "time": "Time", "caddie": "Caddie",
    "clubs": "{name}'s clubs", "clubs_none": "Your clubs", "clubs_sub": "Every club in this book comes from this list. Write today's numbers after the range.", "club": "Club", "stock": "Stock", "today": "Today", "guess": "my guess",
    "changes": "Quick changes",
    "rules": "Rules for today", "rules_sub": "If you only remember one page, remember this one.",
    "out": "Out", "in": "In", "total": "Total", "hole": "Hole", "front_nine": "Front nine", "back_nine": "Back nine", "card": "Scorecard", "rating": "Rating and slope",
    "dot": "Red dot: {name} gets a stroke there.", "gets": "A {index} index gets {list}.", "from_tee": "{n} from {tee}",
    "walk": "The whole walk", "walk_sub": "Numbers sit on the greens.",
    "putting": "Putting cheat sheet", "putting_sub": "How far outside the hole to aim. A cup is about 4 inches wide.", "across": "Putt across the slope",
    "pale": "Pale (1%)", "yellow": "Yellow (3%)", "orange": "Orange (4% and up)", "read": "Read any putt in four steps", "steepest": "Steepest to calmest", "careful": "Careful", "friendly": "Friendly",
    "read_steps": ["**Find the low side first.** Water, drains and valleys pull putts.", "**Match the flag** to the green map. Check the arrow under your ball line.",
                   "**Uphill:** hit it firm, less break. **Downhill:** just touch it, more break.", "**From 30 feet and more,** only think about speed."],
    "memory": "One round to remember", "memory_sub": "Fill this in at the 19th hole.", "shot": "{name}'s score", "memory_lines": ["Best shot of the day", "Worst shot (still smiled)", "Longest putt"], "saw": "I saw", "signed": "Signed",
    "about": "About the numbers", "about_sub": "Made for one friendly round. Local knowledge is always right.", "legal": "Is it legal?",
    "legal_text": "The pages and green maps fit the size limits of Rule 4.3a (4.25 by 7 inches, 3/8 inch for 5 yards). Some competitions only allow books they approve, so ask first.",
    "more": "More notes", "sticker": "Pro shop sticker\nor stamp here", "blank": "Notes", "yards": "yards", "metres": "metres", "yd": "yd", "m": "m",
}
# The same words for a book in metres.
METRIC = {
    "putting_sub": TEXT["putting_sub"].replace("4 inches", "11 cm"),
    "read_steps": [s.replace("30 feet", "9 metres") for s in TEXT["read_steps"]],
}
SKY = {0: "Sun", 1: "Sun", 2: "Clouds", 3: "Cloudy", 45: "Fog", 48: "Fog", 51: "Drizzle", 53: "Drizzle", 55: "Drizzle", 61: "Rain", 63: "Rain", 65: "Heavy", 66: "Ice", 67: "Ice",
       71: "Snow", 73: "Snow", 75: "Snow", 77: "Snow", 80: "Showers", 81: "Showers", 82: "Heavy", 85: "Snow", 86: "Snow", 95: "Storm", 96: "Storm", 99: "Storm"}
SKY_LONG = {"Drizzle", "Showers"}
POINTS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
TEE_COLORS = {"black": "#1b1b1b", "blue": "#2f6bb0", "white": "#ffffff", "gold": "#e2b03a", "yellow": "#f0cc3c", "red": "#c8372d", "green": "#3d8b57", "silver": "#b7bec4", "orange": "#e08334",
              "purple": "#76509e", "pink": "#e58aa8", "brown": "#8a5c3b", "grey": "#8c9196", "gray": "#8c9196"}


class Book:
    def __init__(self, course, weather, folder):
        self.course, self.b, self.weather, self.folder = course, course.book, weather, folder
        self.t = {**TEXT, **({} if course.units == "yd" else METRIC), **(self.b.get("strings") or {})}
        self.units = self.t["yards"] if course.units == "yd" else self.t["metres"]
        self.ud = self.t["yd"] if course.units == "yd" else self.t["m"]
        self.player = self.b.get("player") or {}
        self.holes = [plan.hole(course, n, weather) for n in sorted(course.holes)]
        self.tees = [t for t in course.tees if any(t["name"] in h["tees"] for h in self.holes)]
        for t in self.tees:
            t.setdefault("color", TEE_COLORS.get(t["name"].lower().split()[0], "#8c9991"))
        self.main = course.main or "Tee"
        self.par = sum(h["par"] for h in self.holes)
        self.handicaps = {t["name"]: plan.course_handicap(self.player.get("index"), t, self.par) for t in self.tees}
        self.handicap = self.player.get("course_handicap", self.handicaps.get(self.main))
        self.problems, self.art = [], {}

    def say(self, page, text):
        self.problems.append(f"{page}: {text}")

    def picture(self, name, make):
        """Pictures are drawn once and used in every PDF."""
        if name not in self.art:
            path = os.path.join(self.folder, "pictures", name + ".jpg")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            make().save(path, quality=90, dpi=(300, 300))
            self.art[name] = path
        return self.art[name]

    def order(self):
        """All pages in reading order. Odd ones are fronts. A map is always a back, so that it
        lies above the plan of the same hole when the book is open."""
        pages = [("cover", self.cover), ("how to", self.how), ("brief", self.brief), ("clubs", self.clubs), ("rules", self.rules)]
        for h in self.holes:
            pages += [(f"hole {h['n']} map", lambda p, bleed=0, h=h: self.hole_map(p, h)), (f"hole {h['n']} plan", lambda p, bleed=0, h=h: self.hole_plan(p, h))]
        parts = [self.holes[i:i + 9] for i in range(0, len(self.holes), 9)]
        for k in range(len(parts)):
            pages.append((f"scorecard {k + 1}", lambda p, bleed=0, k=k: self.card(p, parts, k)))
        pages += [("walk", self.walk), ("putting", self.putting), ("memory", self.memory), ("about", self.about)]
        while (len(pages) + 1) % 4:
            pages.insert(-1, ("notes", self.blank))
        pages.append(("back cover", self.back_cover))
        return pages

    # Small helpers

    def head(self, p, title, sub=None, front=True):
        y = 19.4 if front else 10.9
        size = 23.8
        while width(title, "h", size) > R - L and size > 15:
            size -= .6
        p.text(L, y, title, size, "h", GREEN)
        y += 6.6
        if sub:
            y = p.para(L, y, R - L, sub, 8.8, 3.8, color=GREY) - .7
        else:
            y -= 3
        p.line([(L, y), (R, y)], GREEN, .25)
        return y

    def room(self, p, name, y, front):
        limit = 160.8 if front else H - STRIP
        if y > limit:
            self.say(name, f"too much text, {y - limit:.0f} mm over the edge. Shorten it.")

    def lines(self, p, y, bottom, gap=6.2):
        while y <= bottom:
            p.line([(L, y), (R, y)], LINE, .18)
            y += gap

    def tee_dot(self, p, x, y, tee, r=1.05):
        p.dot(x, y, r, fill=tee.get("color", "#ffffff"), line=INK, lw=.23)

    def compass(self, p, x, y, up, r=3.9):
        """A needle that points to north on a map that is turned."""
        p.dot(x, y, r, fill="#ffffff", line=GREEN, lw=.19)
        a = -math.radians(bearing(up))
        dx, dy = math.sin(a), -math.cos(a)
        p.text(x + dx * r * .62, y + dy * r * .62 + .8, self.t["north"], 6.5, "b", GREEN, "center")
        cx, cy = x - dx * r * .22, y - dy * r * .22
        s = r * .5
        p.shape([(cx + dx * s, cy + dy * s), (cx - dx * s - dy * s * .62, cy - dy * s + dx * s * .62), (cx - dx * s * .5, cy - dy * s * .5),
                 (cx - dx * s + dy * s * .62, cy - dy * s - dx * s * .62)], fill=RED)

    # Front matter

    def cover(self, p, bleed=0):
        c = self.b.get("cover") or {}
        w, h = W + 2 * bleed, H + 2 * bleed
        mine = lambda f: f and (f if os.path.isabs(f) else os.path.join(self.folder, f))
        photo, logo, mark = mine(c.get("photo")), mine(c.get("logo")), mine(c.get("wordmark"))
        p.image(self.picture("cover", lambda: maps.cover_picture(self.course, 101, 171, photo)), -bleed, -bleed, w, h)
        p.rect(-bleed, -bleed, w, STRIP + bleed, fill=GREEN)
        for x in (W / 2 - 21, W / 2 + 21):
            p.line([(x - 2.2, 6.7), (x + 2.2, 6.7)], "#ffffff", .3)
        cream, gold = "#f4ecd8", "#cfae62"
        name = c.get("title") or self.b.get("course") or self.course.data["name"]
        # With a photo, the name sits below it. Without, near the top as before.
        y = 171 * maps.HERO + 15 if photo else 34
        if logo:
            art = self.picture_png("logo", lambda: maps.stamp(logo, cream))
            lw, lh = fit_box(art, 30, 19 if photo else 24)
            ly = 171 * maps.HERO - 3 - 1 if photo else STRIP + 9
            p.image(art, W / 2 - lw / 2, ly, lw, lh)
            y = ly + lh + 3
        if mark:
            art = self.picture_png("wordmark", lambda: maps.stamp(mark, cream))
            mw, mh = fit_box(art, 72, 18)
            p.image(art, W / 2 - mw / 2, y + 2, mw, mh)
            y += mh + 9
        else:
            size = 22
            while size > 13 and max((width(t, "h", size) for t in name.split()), default=0) > 80:
                size -= 1
            for row in wrap(name.upper(), 80, size, "h", "h"):
                y += size * PT * 1.02
                p.text(W / 2, y, "".join(t for t, _ in row).strip(), size, "h", cream, "center")
            y += 6.6
        p.line([(W / 2 - 16, y - 2.4), (W / 2 - 3, y - 2.4)], gold, .25)
        p.dot(W / 2, y - 2.4, .55, fill=gold)
        p.line([(W / 2 + 3, y - 2.4), (W / 2 + 16, y - 2.4)], gold, .25)
        p.text(W / 2, y + 3.4, self.t["book"], 8.6, "h", gold, "center", space=2.4)
        who = c.get("line") or " & ".join(self.b.get("players") or [])
        if who:
            p.text(W / 2, 148.5, who, 13.5, "h", cream, "center", space=.2)
        when = c.get("date_line") or (nice_day(self.b["date"], True) if self.b.get("date") else "")
        if when:
            p.text(W / 2, 154.2, when, 9.2, "i", cream, "center")
        if c.get("credit"):
            p.text(W / 2, 161.6, c["credit"][:90], 4.6, "r", "#9fb3a6", "center")

    def picture_png(self, name, make):
        """Like picture, for art that needs its see-through parts."""
        if name not in self.art:
            path = os.path.join(self.folder, "pictures", name + ".png")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            make().save(path)
            self.art[name] = path
        return self.art[name]

    def how(self, p, bleed=0):
        t, tee = self.t, self.main
        y = self.head(p, t["how"], t["how_sub"], False) + 5.6
        say = lambda key: t[key].format(tee=tee, units=self.units)
        x, tx, tw = L + 8, L + 19, R - L - 19

        def sign_line(y):
            for lw, col in ((1.0, GREEN), (.5, "#ffffff")):
                p.line([(x - 6, y + 1.6), (x, y - 1.4), (x + 6, y + .3)], col, lw)
            p.dot(x, y - 1.4, 1.75, fill=GREEN, line="#ffffff", lw=.25)
            p.text(x, y - .5, "1", 7, "b", "#ffffff", "center")

        def sign_circle(y):
            p.dot(x, y - .8, 2.75, fill="#ffffff", line=GREEN, lw=.24)
            p.text(x, y + .2, "150", 8.2, "b", GREEN, "center")

        def sign_ok(y):
            p.oval(x, y - .8, 4.1, 2.5, OK)
            p.text(x, y + .15, "OK", 7.6, "b", "#ffffff", "center")

        def sign_colors(y):
            for i, col in enumerate(maps.SLOPE_COLORS):
                p.rect(x - 6.9 + i * 4.6, y - 2.4, 4.6, 4, fill=col, line=INK, lw=.2)

        rows = [("how_line", sign_line), ("how_circle", sign_circle), ("how_red", lambda y: p.tag(x, y - .8, f"{t['bunker']} 217", RED, size=7.4)), ("how_ok", sign_ok),
                ("how_plays", lambda y: p.text(x, y + .6, "150 ▸153", 10.6, "b", align="center"))]
        if self.course.fine:
            rows += [("how_arrows", lambda y: p.arrow(x, y - .5, 90, 11.5, lw=.75, head=3)), ("how_color", sign_colors)]
        rows += [("how_edge", lambda y: p.text(x, y + .8, "−15", 11.4, "b", align="center"))]
        for key, sign in rows:
            n = len(wrap(say(key), tw, 8.7))
            sign(y + (n - 1) * 1.9)
            y = p.para(tx, y, tw, say(key), 8.7, 3.75) + (3.6 if n == 1 else 2.6)
        y += .8
        p.text(L, y + .6, t["how_tee"], 10.1, "b", RED)
        y = p.bullets(L, y + 5.6, R - L, t["how_steps"], gap=1.9)
        self.room(p, "how to", y - 4, False)

    def brief(self, p, bleed=0):
        t, w = self.t, self.weather
        day = nice_day(self.b["date"]) if self.b.get("date") else ""
        if not w:
            y = self.head(p, t["brief"], f"{day}. {t['brief_none']}" if day else t["brief_none"]) + 7
        else:
            y = self.head(p, t["brief"], t["brief_sub"].format(day=day, read=read_at(w))) + 6.4
            start = plan.clock(self.b["tee_time"]) if self.b.get("tee_time") else None
            hours = [min(23, round(start) + i) for i in range(5)] if start is not None else [8, 10, 12, 14, 16]
            col = lambda i: L + 26.4 + i * 12.9
            for i, h in enumerate(hours):
                p.text(col(i), y, hour_name(h, self.course.units), 9.3, "b", GREEN, "center")
            p.line([(L, y + 1.9), (R, y + 1.9)], GREEN, .25)
            for name, kind in ((t["sky"], "sky"), (t["temp"], "temp"), (t["blows"], "arrow"), (t["from"].format(speed=w["speed"]), "from")):
                y += 6.5
                p.text(L + .4, y, name, 8.4, "s", GREY)
                for i, h in enumerate(hours):
                    r = w["hours"][h]
                    if kind == "arrow":
                        p.arrow(col(i), y - 1.1, (r["from"] + 180) % 360, 4, BLUE, .5, 1.9)
                    else:
                        value = {"sky": SKY.get(r["code"], "?"), "temp": f"{round(r['temp'])}°{w['degrees']}", "from": f"{POINTS[round(r['from'] / 22.5) % 16]} {round(r['wind'])}"}[kind]
                        p.text(col(i), y, value, 8.2 if value in SKY_LONG else 9.1, "s", align="center")
                p.line([(L, y + 1.9), (R, y + 1.9)], LINE, .18)
            y += 8
        items = self.b.get("brief") or auto_brief(self)
        if items:
            p.text(L, y, t["means"], 10.1, "b", RED)
            y = p.bullets(L, y + 5, R - L, items) + 2.2
        if self.b.get("bring"):
            p.text(L, y, t["bring"], 10.1, "b", RED)
            y = p.para(L, y + 5, R - L, self.b["bring"], 8.8, 3.8) + 2.4
        p.text(L, y, t["my_time"], 10.1, "b", RED)
        for name, value in ((t["time"], self.b.get("tee_time")), (t["caddie"], self.b.get("caddie"))):
            y += 6
            p.text(L, y, name, 8.8, "b", GREEN)
            p.line([(L + 13, y + .5), (R, y + .5)], GREEN, .22)
            if value:
                p.text(L + 14, y - .3, value, 9.4, "s")
        self.room(p, "brief", y, True)

    def clubs(self, p, bleed=0):
        t = self.t
        title = t["clubs"].format(name=self.player["name"]) if self.player.get("name") else t["clubs_none"]
        y = self.head(p, title, self.b.get("clubs_note") or t["clubs_sub"], False) + 6.3
        every = self.b.get("clubs") or [{"name": ""} for _ in range(13)]
        top = y - 4.4
        step = min(6.4, 92 / (len(every) + 1))
        p.rect(L + 58, top + step, R - L - 58, step * len(every), fill=GOLD)
        for x, name in ((L + .7, t["club"]), (L + 25.8, f"{t['stock']}, {self.ud}"), (L + 59, t["today"])):
            p.text(x, y, name, 8.8, "b", GREEN)
        p.line([(L, top + step), (R, top + step)], GREEN, .25)
        for c in every:
            y += step
            p.text(L + .7, y, c["name"], 10, "s")
            if c.get("yards"):
                at = p.text(L + 25.8, y, str(c["yards"]), 10, "b")
                if c.get("guess"):
                    p.text(at + 1.2, y, t["guess"], 10, "m", RED)
            if c.get("today"):
                p.text(L + 59, y, str(c["today"]), 10, "b")
            p.line([(L, y + step * .3), (R, y + step * .3)], LINE, .18)
        y += 7.6
        yd = self.course.units == "yd"
        p.text(L, y, t["changes"], 10.1, "b", RED)
        items = self.b.get("quick_changes") or [
            "**Uphill or downhill:** already in the \"plays like\" number.",
            f"**Wet fairways:** driver and 3-wood lose about 10 {self.units} of roll.",
            f"**{'10 mph' if yd else '15 km/h'} in your face:** one more club. From behind: half a club less.",
            f"**Cold, under {'50°F' if yd else '10°C'}:** the longer club when you are between two.",
            "**Wet rough:** one more club, and only aim for the front."]
        y = p.bullets(L, y + 5, R - L, items)
        self.room(p, "clubs", y - 4.5, False)

    def rules(self, p, bleed=0):
        t = self.t
        y = self.head(p, self.b.get("rules_title") or t["rules"], self.b.get("rules_note") or t["rules_sub"]) + 8.6
        for k, rule in enumerate((self.b.get("rules") or [])[:7], 1):
            p.text(L + .4, y + 1.6, str(k), 20, "b", RED)
            p.text(L + 8.4, y - .6, rule["title"], 13.2, "h", GREEN)
            y = p.para(L + 8.4, y + 3.8, R - L - 8.4, rule.get("text", ""), 8.7, 3.7) + 4.4
        extra = self.b.get("rules_extra")
        if extra:
            p.text(L, y - .6, extra["title"], 10.1, "b", RED)
            y = p.para(L, y + 4.4, R - L, extra["text"], 8.8, 3.8) + 4
        self.room(p, "rules", y - 7, True)
        if not self.b.get("rules"):
            self.lines(p, y + 4, 158)

    # Holes

    def hole_map(self, p, h, bleed=0):
        t = self.t
        tag = f"hole {h['n']} map"
        x = p.text(L - .8, 19.2, str(h["n"]), 51, "b", GREEN) + 3
        p.low = 0
        p.text(x, 9.7, f"{t['par']} {h['par']}", 16.7, "h", GREEN)
        got = plan.gets(self.handicap, h["hcp"], len(self.holes) if len(self.holes) in (9, 18) else 18)
        if h["hcp"]:
            say = "" if got is None else (t["give"] if got < 0 else t["no_stroke"] if got == 0 else t["stroke"] if got == 1 else t["strokes"].format(n=got)) + " · "
            p.text(R, 9.7, f"{say}{t['hcp']} {h['hcp']}", 7.6, "s", RED if got else "#6b766f", "right")
        p.line([(x, 12.2), (R, 12.2)], GREEN, .22)
        at = x + 1
        gap = min(12.2, (R - x) / max(1, len(self.tees)))
        for tee in self.tees:
            if tee["name"] in h["tees"]:
                self.tee_dot(p, at, 15.7, tee, .95)
                p.text(at + 1.7, 17, str(card_length(h, tee["name"])), 11, "b")
                at += gap
        x0, y0, w, hh = L, 20.6, R - L, 124.6
        up = unit(h["tees"][h["main"]], h["mid"])
        main = h["plans"][h["main"]]
        view = maps.fit([*h["tees"].values(), *h["ring"], *h["way"], *(s["to"] for s in main)], up, w, hh, (9, 9, 9, 7), at_least=150, most=.95)
        p.image(self.picture(f"hole-{h['n']:02d}", lambda: maps.hole_picture(self.course, view, h)), x0, y0, w, hh, 1.4)
        to = lambda q: (x0 + view.to(q)[0], y0 + view.to(q)[1])
        p.c.saveState()
        path = p.c.beginPath()
        path.roundRect(p.X(x0), p.Y(y0 + hh), w * 72 / 25.4, hh * 72 / 25.4, 4)
        p.c.clipPath(path, stroke=0, fill=0)
        ring = [to(q) for q in maps.smooth(h["ring"])]
        p.shape(ring, fill="#7fe070", alpha=.55)
        p.shape(ring, line="#ffffff", lw=.42)
        spots = Places(x0, y0, w, hh)
        gb = (min(q[0] for q in ring), min(q[1] for q in ring), max(q[0] for q in ring), max(q[1] for q in ring))
        spots.block(gb[0], gb[1], gb[2] - gb[0], gb[3] - gb[1], 1.5)
        spots.block(x0, y0 + hh - 10, 10, 10, 1.5)
        points = [to(main[0]["from"]), *(to(s["to"]) for s in main)]
        for a, b in zip(points, points[1:]):
            spots.block_line(a, b)
        for q in points[1:-1]:
            spots.block(q[0] - 2.4, q[1] - 2.4, 4.8, 4.8, 3)
        for s in self.course.around(("bunker",), h["way"], 45):  # labels should not hide the sand
            q = [to(z) for z in s["pts"]]
            a, b = min(z[0] for z in q), min(z[1] for z in q)
            spots.block(a, b, max(z[0] for z in q) - a, max(z[1] for z in q) - b, .8)
        for q in h["tees"].values():
            q = to(q)
            spots.block(q[0] - 1.5, q[1] - 1.5, 3, 3, 2)
        self.arcs(p, h, view, to, spots, main)
        for lw, col in ((.82, GREEN), (.42, "#ffffff")):
            p.line(points, col, lw)
        ok = self.ok_spot(h)
        if ok:
            q = to(ok)
            spots.block(q[0] - 2.6, q[1] - 1.9, 5.2, 3.8, 3)
            p.oval(q[0], q[1], 2.6, 1.85, OK, "#ffffff", .25)
            p.text(q[0], q[1] + .85, "OK", 6.7, "b", "#ffffff", "center")
            if any(inside(ok, s["pts"]) for s in self.course.around(("bunker", "water"), [ok], 1)) or self.course.in_sea(ok):
                self.say(tag, "the OK spot is in sand or water. Change ok_at.")
        q = to(h["mid"])
        p.dot(q[0], q[1], .95, fill=RED, line="#ffffff", lw=.3)
        for tee in reversed(self.tees):
            if tee["name"] in h["tees"]:
                self.tee_dot(p, *to(h["tees"][tee["name"]]), tee, 1.05)
        if not self.tees:
            p.dot(*points[0], 1.05, fill="#ffffff", line=INK, lw=.23)
        for k, q in enumerate(points[1:-1], 1):
            p.dot(q[0], q[1], 2.35, fill=GREEN, line="#ffffff", lw=.38)
            p.text(q[0], q[1] + 1.13, str(k), 9.1, "b", "#ffffff", "center")
        self.shot_labels(p, main, to, spots)
        self.hazard_tags(p, h, to, spots)
        for word in h["words"].get("labels") or []:
            q = to(self.place(h, word))
            ww = width(word["text"], "i", 10.6)
            q = spots.put(ww, 4, [q, (q[0], q[1] - 5), (q[0], q[1] + 5), (q[0], q[1] - 10), (q[0], q[1] + 10)])
            p.outlined(q[0], q[1] + 1.2, word["text"], 10.6, "i", "#ffffff", "#0d2a33")
        self.compass(p, x0 + 5.4, y0 + hh - 5.4, up)
        p.c.restoreState()
        c = p.c
        c.setStrokeColorRGB(.07, .216, .165)
        c.setLineWidth(.7)
        c.roundRect(p.X(x0), p.Y(y0 + hh), w * 72 / 25.4, hh * 72 / 25.4, 4, stroke=1, fill=0)

    def arcs(self, p, h, view, to, spots, main):
        """Dashed lines at 100, 150 and 200 to the middle of the green."""
        way, mid = h["way"], h["mid"]
        lanes = [s["pts"] for s in self.course.around(("fairway",), way, 5)]
        for far in (100, 150, 200):
            r = far * self.course.u
            if r > dist(way[0], mid) * (.82 if h["par"] > 3 else 0):
                continue
            # The way crosses this distance somewhere, start from there.
            line, best = way, None
            for a, b in zip(line, line[1:]):
                for i in range(41):
                    q = (a[0] + (b[0] - a[0]) * i / 40, a[1] + (b[1] - a[1]) * i / 40)
                    e = abs(dist(q, mid) - r)
                    if best is None or e <= best[0]:
                        best = (e, q)
            base = math.atan2(best[1][1] - mid[1], best[1][0] - mid[0])
            at = lambda m: (mid[0] + r * math.cos(base + m / r), mid[1] + r * math.sin(base + m / r))
            on = [m for m in range(-45, 46, 2) if any(inside(at(m), f) for f in lanes)]
            run = [m for m in on if abs(m) < 8] or ([min(on, key=abs)] if on else [])
            if run:
                a = b = run[0]
                while a - 2 in on:
                    a -= 2
                while b + 2 in on:
                    b += 2
            else:
                a, b = -14, 14
            a, b = max(a, -34), min(b, 34)
            n = max(2, int((b - a) / 3))
            pts = [to(at(a + (b - a) * i / n)) for i in range(n + 1)]
            p.line(pts, "#ffffff", .3, (1.1, .8), cap=0)
            ends = [(at(b + 9 / view.k * .33), at(b)), (at(a - 9 / view.k * .33), at(a))]
            x, y = spots.put(5.2, 5.2, [to(e[0]) for e in ends])
            p.dot(x, y, 2.45, fill="#ffffff", line=GREEN, lw=.24)
            p.text(x, y + 1, str(far), 7.9, "b", GREEN, "center")

    def shot_labels(self, p, main, to, spots):
        for s in main:
            if not s["club"] and not s.get("short"):
                continue
            a, b = to(s["from"]), to(s["to"])
            plays = f", {self.t['plays']} {s['plays']}" if s["last"] and abs(s["plays"] - s["real"]) >= 3 else f" {self.ud}"
            low = f"{s['real']}{plays}"
            w = max(width(s["club"], "b", 8.3), width(low, "m", 8.3)) + 2.6
            hh = 7.6 if s["club"] else 4.4
            tries = []
            for f in (.5, .4, .6, .3, .7, .2, .8):
                m = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                for off in (w / 2 + 2, w / 2 + 6):
                    tries += [(m[0] + off, m[1]), (m[0] - off, m[1])]
            x, y = spots.put(w, hh, tries)
            p.c.setFillAlpha(.93)
            p.rect(x - w / 2, y - hh / 2, w, hh, fill="#ffffff", r=.6)
            p.c.setFillAlpha(1)
            if s["club"]:
                p.text(x, y - .55, s["club"], 8.3, "b", align="center")
            p.text(x, y + (2.75 if s["club"] else 1.05), low, 8.3, "m", align="center")

    def hazard_tags(self, p, h, to, spots):
        """Red tags for the trouble off the tee. book.json can replace them or switch them off."""
        own = h["words"].get("hazards")
        if own is not None:
            tags = [(f"{x['text']}", self.place(h, x), 1 if x.get("side") == "left" else -1) for x in own]
        else:
            tags = [(f"{self.t['carry'] + ' ' if x['carry'] else self.t[x['kind']] + ' '}{x['yards']}", x["at"], x["side"]) for x in h["hazards"][:3 if h["par"] > 3 else 1]]
        for text, at, side in tags:
            q = to(at)
            w = width(text, "b", 7.2) + 2.2
            d = -1 if side > 0 else 1  # left of the shot is left on the page
            tries = [(q[0] + d * (w / 2 + 1.4), q[1]), (q[0] + d * (w / 2 + 1), q[1] + 4.2), (q[0] + d * (w / 2 + 1), q[1] - 4.2), (q[0] - d * (w / 2 + 1.4), q[1]),
                     (q[0], q[1] + 4.4), (q[0], q[1] - 4.4)]
            x, y = spots.put(w, 3.7, tries)
            p.tag(x, y, text, RED)

    def place(self, h, x):
        """Where a label from book.json goes: at so many yards from the main tee, so far to a side of the hole."""
        from .geo import along, path_length
        way = h["way"]
        m = min(x.get("at", 0) * self.course.u, path_length(way) + 60)
        q, a = along(way, m), along(way, m + 1)
        off = x.get("off", 40 if x.get("side") in ("left", "right") else 0) * self.course.u
        return add(q, left_of(unit(q, a)), off if x.get("side") == "left" else -off)

    def ok_spot(self, h):
        """The safe miss, a few steps off the green on the side that the plan names."""
        want = h["words"].get("ok_at")
        if not want:
            return None
        if isinstance(want, dict):
            return self.place(h, want)
        d = h["green"]["dir"]
        s = left_of(d)
        v = (0.0, 0.0)
        for word, k in (("short", (-1, 0)), ("front", (-1, 0)), ("long", (1, 0)), ("back", (1, 0)), ("left", (0, 1)), ("right", (0, -1))):
            if word in want.lower():
                v = add(add(v, d, k[0]), s, k[1])
        if v == (0.0, 0.0):
            return None
        v = unit((0, 0), v)
        edge = max((c for c in cuts(h["mid"], v, h["ring"]) if c > 0), default=12)
        # A few metres off the edge. Move on when that is in a bunker.
        for more in (9, 6, 13, 17, 21, 4):
            q = add(h["mid"], v, edge + more)
            if not any(inside(q, x["pts"]) for x in self.course.around(("bunker", "water"), [q], 1)) and not self.course.in_sea(q):
                return q
        return add(h["mid"], v, edge + 9)

    def hole_plan(self, p, h, bleed=0):
        t, words, name = self.t, h["words"], f"hole {h['n']} plan"
        y = 18.6
        title = words.get("title") or f"{t['hole']} {h['n']}"
        size = 20.7
        rows = two_rows(title, R - L, size)
        while not rows:
            size -= .7
            rows = two_rows(title, R - L, size)
        for row in rows:
            p.text(L, y, row, size, "h", GREEN)
            y += 7.6
        y -= 1.5
        if words.get("note"):
            y = p.para(L, y, R - L, words["note"], 9.3, 4.05)
        y -= 1.7
        shown = [q for q in self.tees if q["name"] in h["plans"]] or [{"name": n, "color": "#ffffff"} for n in h["plans"]]
        p.line([(L, y), (R, y)], LINE, .18)
        for tee in shown:
            if tee["name"] == h["main"] and len(shown) > 1:
                p.rect(L, y, R - L, 6.4, fill=GOLD)
            self.tee_dot(p, L + 1.8, y + 3.25, tee, .95)
            p.text(L + 3.7, y + 4.5, str(card_length(h, tee["name"])), 9.9, "b")
            x = L + 13.6
            shots = h["plans"][tee["name"]]
            size = 9.9
            while size > 7.4 and self.shots_width(shots, size) > R - x - .5:
                size -= .3
            for k, s in enumerate(shots):
                if not s["club"] and not s.get("short"):
                    break  # no clubs were given, so leave room to write
                if k:
                    x = p.text(x + .9, y + 4.5, "›", size, "b", RED) + .9
                x = p.text(x, y + 4.5, s["club"], size, "b")
                if k or s["last"]:
                    far = f"{s['real']}" + (f" ▸{s['plays']}" if s["last"] and abs(s["plays"] - s["real"]) >= 3 else "")
                    x = p.text(x + (1 if s["club"] else 0), y + 4.5, far, size, "r", "#45524b")
            y += 6.4
            p.line([(L, y), (R, y)], LINE, .18)
        y += 5
        tab = max(12.9, max(width(t[key], "b", 9.5) for key in ("aim", "ok", "never")) + 1.6)
        for key, color in (("aim", GREEN), ("ok", OK), ("never", RED)):
            if words.get(key):
                p.text(L, y, t[key], 9.5, "b", color)
                y = p.para(L + tab, y, R - L - tab, words[key], 8.9, 3.9) + 1
        y -= 1.6
        side = 27.2
        high = 57.0
        note = words.get("warning")
        need = 6 + (4.6 if note else 0)
        if y + high + need > 155:
            high = max(43.0, 155 - need - y)
        if y + high + need > 157:
            self.say(name, f"too much text, {y + high + need - 157:.0f} mm over the edge. Shorten the note, aim, ok or never.")
        self.green_box(p, h, L, y, R - L - side - 2.2, high)
        p.low = 0
        end = self.side_box(p, h, R - side, y, side, name)
        if end > y + high + 1.5 and end > 154:
            self.say(name, "the putting text is too long. Shorten putts.")
        y += high
        if note:
            y = p.para(L, y + 3.6, R - L, note, 7, 2.9, color=RED) - 1.8
        y = max(y, end - 3 if end > y else y)
        self.lines(p, y + 5.6, 152.5, 5.4)
        p.text(L, 160.4, t["score"], 7.6, "s", GREEN)
        a = L + width(t["score"], "s", 7.6) + 1.2
        p.line([(a, 160.9), (a + 9.6, 160.9)], GREEN, .22)
        b = p.text(a + 12.6, 160.4, t["putts"], 7.6, "s", GREEN) + 1.2
        p.line([(b, 160.9), (b + 9.6, 160.9)], GREEN, .22)
        c = p.text(b + 12.6, 160.4, t["notes"], 7.6, "s", GREEN) + 1.2
        p.line([(c, 160.9), (R, 160.9)], GREEN, .22)

    def shots_width(self, shots, size):
        w = 0
        for k, s in enumerate(shots):
            w += (width("›", "b", size) + 1.8 if k else 0) + width(s["club"], "b", size)
            if k or s["last"]:
                w += 1 + width(f"{s['real']}" + (f" ▸{s['plays']}" if s["last"] and abs(s["plays"] - s["real"]) >= 3 else ""), "r", size)
        return w

    def green_box(self, p, h, x0, y0, w, hh):
        g, t = h["green"], self.t
        d = g["dir"]
        near = [q for q in h["ring"] if dist(q, h["mid"]) < 27] or h["ring"]
        # Rule 4.3a: 3/8 inch for 5 yards is 1 to 480. Stay a little under it.
        view = maps.fit([*near, h["mid"]], d, w, hh, (3.5, 6.5, 3.5, 6.5), most=1000 / 490)
        self.scale = view.k
        to = lambda q: (x0 + view.to(q)[0], y0 + view.to(q)[1])
        c = p.c
        c.saveState()
        path = c.beginPath()
        path.roundRect(p.X(x0), p.Y(y0 + hh), w * 72 / 25.4, hh * 72 / 25.4, 4)
        c.clipPath(path, stroke=0, fill=0)
        p.rect(x0, y0, w, hh, fill="#dce8cb")
        reach = math.hypot(w, hh) / view.k / 2
        for kinds, fill, line in ((("fairway",), "#c3dda3", None), (("water",), "#a9cfe0", "#6d9fb8"), (("green",), "#d3e9b9", "#8fae7a"), (("bunker",), "#f3e3b3", "#b9994f")):
            for s in self.course.around(kinds, [view.c], reach):
                if s["kind"] != "green" or not inside(h["mid"], s["pts"]):
                    p.shape([to(q) for q in maps.smooth(s["pts"])], fill=fill, line=line, lw=.2)
        ring = maps.smooth(h["ring"])
        out = [to(q) for q in ring]
        c.saveState()
        p.shape(out, clip=True)
        if g.get("grid"):
            p.image(self.picture(f"green-{h['n']:02d}", lambda: maps.slopes_picture(g, view)), x0, y0, w, hh)
        else:
            p.rect(x0, y0, w, hh, fill="#dff0c8")
            m = to(h["mid"])
            step = 5 * self.course.u * view.k
            for i in range(-12, 13):
                p.line([(m[0] + i * step, y0), (m[0] + i * step, y0 + hh)], "#a9c78c", .12)
                p.line([(x0, m[1] + i * step), (x0 + w, m[1] + i * step)], "#a9c78c", .12)
        c.restoreState()
        p.shape(out, line=GREEN, lw=.47)
        if g.get("grid"):
            self.slope_arrows(p, h, view, to, ring)
        q = to(h["mid"])
        p.dot(q[0], q[1], .95, fill="#e9f5dc", line=GREEN if not g.get("grid") else None, lw=.2)
        p.shape([(x0 + w / 2 - 1.35, y0 + hh - .6), (x0 + w / 2 + 1.35, y0 + hh - .6), (x0 + w / 2, y0 + hh - 2.8)], fill="#10231b")
        c.restoreState()
        c.setStrokeColorRGB(.07, .216, .165)
        c.setLineWidth(.7)
        c.roundRect(p.X(x0), p.Y(y0 + hh), w * 72 / 25.4, hh * 72 / 25.4, 4, stroke=1, fill=0)

    def slope_arrows(self, p, h, view, to, ring):
        g = h["green"]
        f = g["grid"]
        xs, ys = f["xs"], f["ys"]
        m = to(h["mid"])
        step = max(7.4, min(9.4, 4.4 * view.k))
        x0 = min(q[0] for q in map(to, ring))
        y0 = min(q[1] for q in map(to, ring))
        x1 = max(q[0] for q in map(to, ring))
        y1 = max(q[1] for q in map(to, ring))
        off = (m[0] - view.to(h["mid"])[0], m[1] - view.to(h["mid"])[1])
        i0, i1 = math.floor((x0 - m[0]) / step), math.ceil((x1 - m[0]) / step)
        j0, j1 = math.floor((y0 - m[1]) / step), math.ceil((y1 - m[1]) / step)
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                sx, sy = m[0] + i * step, m[1] + (j + .5) * step
                q = view.back(sx - off[0], sy - off[1])
                if not inside(q, ring) or min(dist(q, r) for r in ring) < 2.0 / view.k * 1.05:
                    continue
                c = min(len(xs) - 1, max(0, round((q[0] - xs[0]) / (xs[1] - xs[0]))))
                r = min(len(ys) - 1, max(0, round((q[1] - ys[0]) / (ys[1] - ys[0]))))
                gx, gy, s = f["gx"][r, c], f["gy"][r, c], f["slope"][r, c]
                if s < .5:
                    p.dot(sx, sy, .35, fill=GREEN)
                    continue
                a = math.degrees(math.atan2(-gx * view.right[0] - gy * view.right[1], -gx * view.up[0] - gy * view.up[1]))
                big = min(1, s / 6)
                p.arrow(sx, sy, a, 2.6 + 3.2 * big, "#0f2a20", .3 + .26 * big, 1.25 + .65 * big)
        for key, col in (("high", RED), ("low", BLUE)):
            q = to(g[key])
            v = unit(m, q)
            w = width(self.t[key], "b", 7) + 2.6
            p.tag(max(L + w / 2 + .8, min(L + view.w - w / 2 - .8, q[0] + v[0] * 3.4)), max(off[1] + 2.6, min(off[1] + view.h - 5, q[1] + v[1] * 2.6)), self.t[key], col, size=7, h=3.2)

    def side_box(self, p, h, x, y, w, name):
        g, t = h["green"], self.t
        front, back = h["words"].get("edges") or (g["front"], g["back"])
        p.rect(x, y + 4.8, w, 4.8, fill="#e8efdc")
        p.rect(x, y, w, 14.4, line=GREEN, lw=.22, r=.9)
        for k, (label, value) in enumerate(((t["back"], f"+{abs(back)}"), (t["middle"], "0"), (t["front"], f"−{abs(front)}"))):
            p.text(x + 1.4, y + 3.35 + k * 4.8, label, 7.4, "m")
            p.text(x + w - 1.3, y + 3.5 + k * 4.8, value, 9.7, "b", align="right")
        y += 19
        p.text(x, y, t["putts"], 8.3, "b", GREEN)
        y = p.para(x, y + 3.5, w, h["words"].get("putts") or self.putt_words(g), 7.9, 3.35) + 1.7
        p.text(x, y, t["wind"] if h["wind"] else t["wind_blank"], 8.3, "b", GREEN)
        y += 1.6
        if not h["wind"]:
            for k in (0, 1):
                p.dot(x + 5 + k * 13, y + 5, 4.6, fill="#f4f8f8", line=BLUE, lw=.2)
            return y + 11
        for k in h["wind"]:
            p.dot(x + 2.6, y + 3, 2.5, fill="#e3eef3", line=BLUE, lw=.2)
            if k["words"] != ["calm"]:
                p.arrow(x + 2.6, y + 3, k["turn"], 3.6, BLUE, .55, 1.8)
            p.text(x + 6.4, y + 2.4, span_name(k["from"], k["until"], self.course.units), 7.4, "b", BLUE)
            end = p.para(x + 6.4, y + 5.2, w - 6.4, ", ".join(t[q] for q in k["words"]), 7.2, 2.7)
            y = max(y + 6.6, end - 1.6)
        return y

    def putt_words(self, g):
        t = self.t
        if g.get("tilt") is None:
            return t["grid"].format(unit=self.units)
        if not g["falls"]:
            return t["flat"]
        return f"{t['falls']} {(' ' + t['and'] + ' ').join(t[f] for f in g['falls'])}."

    # The end of the book

    def card(self, p, parts, k, bleed=0):
        t, holes = self.t, parts[k]
        front = p.front
        names = [t["front_nine"], t["back_nine"]] if len(parts) == 2 else [t["card"]] if len(parts) == 1 else [f"{t['card']} {i + 1}" for i in range(len(parts))]
        who = " & ".join(self.b.get("players") or [])
        sub = self.b.get("card_note") if k else ", ".join(q for q in (who, nice_day(self.b["date"], True) if self.b.get("date") else "") if q)
        y = self.head(p, names[k], sub or self.b.get("course") or self.course.data["name"], front) + 1.4
        tees, players = self.tees[:4], (self.b.get("players") or ["", ""])[:4]
        fixed = [7.6, 5.6, 7]
        tw = min(11.4, (R - L - sum(fixed) - 11 * len(players)) / max(1, len(tees)))
        pw = (R - L - sum(fixed) - tw * len(tees)) / len(players)
        cols = [*fixed, *[tw] * len(tees), *[pw] * len(players)]
        xs = [L]
        for c in cols:
            xs.append(xs[-1] + c)
        mid = lambda i: (xs[i] + xs[i + 1]) / 2
        for i, name in enumerate([t["hole"], t["par"], t["hcp"], *[q["name"] for q in tees], *players]):
            size = 7.7
            while width(name, "b", size) > cols[i] - .8 and size > 5:
                size -= .3
            p.text(mid(i), y + 4, name, size, "b", GREEN, "center")
        y += 6
        p.line([(L, y), (R, y)], GREEN, .28)
        sums = [("in" if k and len(parts) > 1 else "out", holes)]
        if len(parts) == 1:
            sums = [("total", holes)]
        elif k == len(parts) - 1:
            sums.append(("total", self.holes))
        step = min(9.4, ((150 if front else 141) - y) / (len(holes) + len(sums)))
        top = y
        for h in holes:
            base = y + step / 2 + 1.75
            p.text(mid(0), base + .5, str(h["n"]), 14.1, "b", GREEN, "center")
            p.text(mid(1), base, str(h["par"]), 9.7, "s", align="center")
            if h["hcp"]:
                got = plan.gets(self.handicap, h["hcp"], 9 if len(self.holes) == 9 else 18)
                p.text(mid(2) - (.6 if got else 0), base, str(h["hcp"]), 9.7, "s", align="center")
                for i in range(max(0, got or 0)):
                    p.dot(xs[3] - .9 - i * 1.2, base - 3, .42, fill=RED)
            for i, tee in enumerate(tees):
                p.text(mid(3 + i), base, str(card_length(h, tee["name"])), 9.7, "s", align="center")
            y += step
            p.line([(L, y), (R, y)], LINE, .18)
        for key, group in sums:
            p.rect(L, y, R - L, step, fill=GREEN)
            base = y + step / 2 + 1.75
            p.text(mid(0), base, t[key], 9.7 if width(t[key], "b", 9.7) < 7.2 else 8, "b", "#ffffff", "center")
            p.text(mid(1), base, str(sum(h["par"] for h in group)), 9.7, "s", "#ffffff", "center")
            for i, tee in enumerate(tees):
                p.text(mid(3 + i), base, f"{sum(card_length(h, tee['name']) or 0 for h in group):,}", 9.2, "s", "#ffffff", "center")
            y += step
        for x in xs:
            p.line([(x, top), (x, y)], LINE, .18)
        y += 5.2
        if k == len(parts) - 1:
            rated = [f"{q['name']} {q['rating']} / {q['slope']}" for q in tees if q.get("rating")]
            if rated:
                y = p.para(L, y, R - L, f"{t['rating']}: {', '.join(rated)}.", 8.3, 3.6)
        if k == 0 and self.handicap:
            line = t["dot"].format(name=self.player.get("name") or "You")
            if self.player.get("index") is not None and any(v is not None for v in self.handicaps.values()):
                line += " " + t["gets"].format(index=self.player["index"], list=", ".join(t["from_tee"].format(n=v, tee=q) for q, v in self.handicaps.items() if v is not None))
            y = p.para(L, y, R - L, line, 8.3, 3.6)
        self.room(p, f"scorecard {k + 1}", y - 3.6, front)

    def walk(self, p, bleed=0):
        t = self.t
        y = self.head(p, t["walk"], t["walk_sub"], p.front) + 2.4
        w, hh = R - L, 106.5
        view = maps.course_view(self.course, w, hh)
        p.image(self.picture("course", lambda: maps.course_picture(self.course, view)), L, y, w, hh, 1.4)
        to = lambda q: (L + view.to(q)[0], y + view.to(q)[1])
        for lw, col in ((.85, GREEN), (.4, "#ffe14d")):
            for h in self.holes:
                p.line([to(h["way"][0]), *(to(q) for q in h["way"][1:])], col, lw)
        spots = [list(to(h["mid"])) for h in self.holes]
        for _ in range(60):  # push numbers apart that sit on top of each other
            for i, a in enumerate(spots):
                for b in spots[i + 1:]:
                    d = math.hypot(a[0] - b[0], a[1] - b[1]) or .01
                    if d < 4.7:
                        k = (4.7 - d) / 2 / d
                        dx, dy = (a[0] - b[0]) * k, (a[1] - b[1]) * k
                        a[0], a[1], b[0], b[1] = a[0] + dx, a[1] + dy, b[0] - dx, b[1] - dy
        stars = set(self.b.get("highlights") or [])
        for h, q in zip(self.holes, spots):
            p.dot(q[0], q[1], 2.2, fill=RED if h["n"] in stars else GREEN, line="#ffffff", lw=.32)
            p.text(q[0], q[1] + 1.03, str(h["n"]), 8.3, "b", "#ffffff", "center")
        corners = [(L + w - 5.4, y + 5.4), (L + 5.4, y + 5.4), (L + 5.4, y + hh - 5.4), (L + w - 5.4, y + hh - 5.4)]
        far = max(corners, key=lambda c: min(math.hypot(c[0] - q[0], c[1] - q[1]) for q in spots))
        self.compass(p, *far, view.up)
        p.rect(L, y, w, hh, line=GREEN, lw=.25, r=1.4)
        y += hh + 5
        if self.b.get("walk"):
            y = p.para(L, y, w, self.b["walk"], 8.8, 3.8)
        self.room(p, "walk", y - 3.8, p.front)

    def putting(self, p, bleed=0):
        t = self.t
        y = self.head(p, t["putting"], t["putting_sub"], p.front) + 6.6
        metric = self.course.units != "yd"
        cols = ["1.5 m", "3 m", "6 m"] if metric else ["5 ft", "10 ft", "20 ft"]
        table = [("pale", ["5 cm", "12 cm", "30 cm"] if metric else ["2 in", "5 in", "1 ft"]), ("yellow", ["18 cm", "40 cm", "90 cm"] if metric else ["7 in", "16 in", "3 ft"]),
                 ("orange", ["23 cm +", "55 cm +", "1.2 m +"] if metric else ["9 in +", "22 in +", "4 ft +"])]
        p.text(L + .4, y, t["across"], 8.4, "s", GREY)
        at = lambda i: L + 49.6 + i * 13.6
        for i, name in enumerate(cols):
            p.text(at(i), y, name, 9.1, "b", GREEN, "center")
        y += 2.3
        p.line([(L, y), (R, y)], GREEN, .25)
        for (key, values), fill in zip(table, maps.SLOPE_COLORS):
            p.rect(L + 42.8, y, R - L - 42.8, 6.6, fill=fill)
            p.text(L + .4, y + 4.4, t[key], 8.4, "s", GREY)
            for i, v in enumerate(values):
                p.text(at(i), y + 4.5, v, 9.1, "b", align="center")
            y += 6.6
            p.line([(L, y), (R, y)], LINE, .18)
        y += 7
        p.text(L, y, t["read"], 10.1, "b", RED)
        steps = list(t["read_steps"])
        if self.b.get("putting_tip"):
            steps[0] = self.b["putting_tip"]
        y = p.bullets(L, y + 5, R - L, steps, gap=1.5) + 3.4
        extra = self.b.get("putting_extra")
        if extra:
            p.text(L, y, extra["title"], 10.1, "b", RED)
            y = p.para(L, y + 5, R - L, extra["text"], 8.8, 3.8) + 3.4
        rated = sorted((h for h in self.holes if h["green"].get("tilt") is not None), key=lambda h: -h["green"]["tilt"])
        if len(rated) >= 6:
            n = min(5, len(rated) // 3)
            p.text(L, y, t["steepest"], 10.1, "b", RED)
            y = p.para(L, y + 5, R - L, f"**{t['careful']}:** {', '.join(str(h['n']) for h in rated[:n])}.  **{t['friendly']}:** {', '.join(str(h['n']) for h in rated[-n:][::-1])}.", 8.8, 3.8)
        self.room(p, "putting", y - 3.8, p.front)

    def memory(self, p, bleed=0):
        t, m = self.t, self.b.get("memory") or {}
        y = self.head(p, m.get("title") or t["memory"], t["memory_sub"], p.front) + 7
        for line in [t["shot"].format(name=n) for n in self.b.get("players") or [""] if n] + list(m.get("lines") or t["memory_lines"]):
            p.text(L, y, line, 8.8, "b", GREEN)
            p.line([(L + width(line, "b", 8.8) + 2, y + .8), (R, y + .8)], GREEN, .22)
            y += 7.1
        if m.get("saw"):
            y += 1.6
            p.text(L, y, t["saw"], 10.1, "b", RED)
            y += 5.6
            x = L
            for item in m["saw"]:
                w = width(item, "m", 8.8) + 8
                if x + w > R + 3:
                    x, y = L, y + 5.8
                p.rect(x, y - 2.6, 2.7, 2.7, line=GREEN, lw=.25, r=.5)
                p.text(x + 4, y, item, 8.8)
                x += w
            y += 9
        p.text(L, y, t["signed"], 10.1, "b", RED)
        bottom = 158 if p.front else 144
        self.lines(p, y + 9, bottom, 9)
        self.room(p, "memory", y, p.front)

    def about(self, p, bleed=0):
        t, d = self.t, self.course.data
        y = self.head(p, t["about"], t["about_sub"], p.front) + 5.4
        near = "3 to 5"
        items = []
        if any(q["words"].get("yards") for q in self.holes):
            items.append("**Distances per tee, par and handicap** come from the scorecard" + (f" ({self.b['card_source']})" if self.b.get("card_source") else "") + ".")
        items.append(f"**Shapes** of greens, bunkers and tees are from OpenStreetMap contributors (ODbL). Distances are measured on that map, so allow {near} {self.units}.")
        if d.get("photo") and self.b.get("map") != "drawn":
            items.append(f"**Aerial photos** are {d['photo']['credit'].replace(' (public domain)', '')} images, public domain.")
        if d.get("heights"):
            if d["heights"]["fine"]:
                items.append(f"**Green slopes and hills** are computed from the USGS one meter laser survey{', flown ' + d['heights']['survey'] if d['heights']['survey'] else ''}. It shows the general tilt, not every small roll.")
            else:
                items.append(f"**Hills** come from a coarse height model ({d['heights']['credit']}). It is too coarse for greens.")
        if self.weather:
            items.append(f"**Weather** is the forecast of {self.weather['credit']}, read {read_at(self.weather)}.")
        if (self.b.get("cover") or {}).get("credit"):
            items.append(f"**Cover:** {self.b['cover']['credit'].replace('Photo: ', 'photo by ')}.")
        items += [q for q in self.b.get("sources") or []]
        y = p.bullets(L, y, R - L, items, 8.5, 3.6, 1.1) + 2.2
        p.text(L, y, t["legal"], 10.1, "b", RED)
        y = p.para(L, y + 4.8, R - L, t["legal_text"], 8.5, 3.6) + 2.6
        self.room(p, "about", y - 6, p.front)
        bottom = 157 if p.front else 143
        if y < bottom - 8:
            p.text(L, y, t["more"], 10.1, "b", RED)
            self.lines(p, y + 7.5, bottom, 6.8)

    def blank(self, p, bleed=0):
        y = self.head(p, self.t["blank"], None, p.front)
        self.lines(p, y + 9, 157 if p.front else 144, 8)

    def back_cover(self, p, bleed=0):
        p.rect(-bleed, -bleed, W + 2 * bleed, H + 2 * bleed, fill=GREEN)
        cream = "#f4ecd8"
        c = self.b.get("cover") or {}
        title = c.get("back") or self.b.get("course") or self.course.data["name"]
        size = 20.5
        while width(title, "h", size) > R - L and size > 11:
            size -= .5
        p.text(W / 2, 24, title, size, "h", cream, "center")
        w, hh = R - L, 63.5
        def make():
            view = maps.course_view(self.course, w, hh, 5)
            if view.up != (0, 1) and hh < w:  # a wide window fits a wide course without turning it
                pts = [tuple(q) for h in self.course.holes.values() for q in [*h["line"], *h["green"]]]
                view = maps.fit(pts, (0, 1), w, hh, (5,) * 4)
            return maps.night_picture(self.course, view)
        p.image(self.picture("back", make), L, 32, w, hh)
        p.rect(L, 32, w, hh, line="#cfae62", lw=.3)
        main = next((q for q in self.tees if q["name"] == self.main), None)
        total = sum(card_length(h, self.main) or 0 for h in self.holes) if main else 0
        p.text(W / 2, 103, c.get("back_line") or f"{self.t['par']} {self.par}." + (f" {total:,} {self.units}, {main['name']}." if main else ""), 10.4, "i", "#cfae62", "center")
        p.dot(W / 2, 128, 15.6, fill="#f6efdf", line="#cfae62", lw=.25)
        p.dot(W / 2, 128, 14, line="#cfae62", lw=.2, dash=(1, .8))
        y = 127.4
        for line in self.t["sticker"].split("\n"):
            p.text(W / 2, y, line, 8, "i", "#7d6a3c", "center")
            y += 3.6


def fit_box(path, w, h):
    """The size of a picture shrunk to fit in w by h millimetres."""
    from PIL import Image
    with Image.open(path) as im:
        k = min(w / im.width, h / im.height)
        return im.width * k, im.height * k


def card_length(h, tee):
    """The length on the scorecard, or the length on the map when there is no card."""
    return (h["words"].get("yards") or {}).get(tee) or (h["map_length"] if tee == h["main"] else "")


def two_rows(text, w, size):
    """A title on one line, or on two of about the same length. None when it does not fit."""
    if width(text, "h", size) <= w:
        return [text]
    words = text.split(" ")
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        wa, wb = width(a, "h", size), width(b, "h", size)
        if max(wa, wb) <= w:
            cost = abs(wa - wb) - (25 if a[-1] in ".!?:" else 8 if a[-1] == "," else 0)
            if best is None or cost < best[0]:
                best = (cost, [a, b])
    if best:
        return best[1]
    return [text] if size < 9 else None


def read_at(w):
    d = date.fromisoformat(w["read"][:10])
    return f"{d.strftime('%b')} {d.day}, {w['read'][-5:]}"


def nice_day(day, year=False):
    d = date.fromisoformat(day)
    return d.strftime("%A, %B ") + str(d.day) + (f", {d.year}" if year else "")


def hour_name(h, units):
    """8am where people count to twelve, 8:00 elsewhere."""
    h = h % 24
    whole, minute = int(h), round((h - int(h)) * 60)
    if units != "yd":
        return f"{whole}:{minute:02d}"
    return f"{(whole - 1) % 12 + 1}{f':{minute:02d}' if minute else ''}{'am' if whole < 12 else 'pm'}"


def span_name(a, b, units):
    a, b = round(a * 2) / 2, round(b * 2) / 2
    first, last = hour_name(a, units), hour_name(b, units)
    if units == "yd" and b == 12:
        last = "noon"
    elif units == "yd" and first[-2:] == last[-2:]:
        first = first[:-2]
    return f"{first}-{last}"


def auto_brief(book):
    """What the forecast means, when book.json does not say it better."""
    w = book.weather
    if not w:
        return []
    start = plan.clock(book.b["tee_time"]) if book.b.get("tee_time") else 8
    hours = [h for h in w["hours"] if start - .5 <= h["hour"] <= start + (5 if book.b.get("tee_time") else 9)]
    before = sum(h["mm"] for h in w["hours"] if h["hour"] < start)
    during = sum(h["mm"] for h in hours)
    f = w["degrees"] == "F"
    out = []
    if before > 1 or during > 1:
        out.append("**Wet ground.** The ball will not roll much. Fly it to the number and hit uphill putts firmly.")
    if during > .3:
        out.append("**Rain is likely while you play.** Two dry gloves and a towel under the umbrella.")
    top, gust = max(h["wind"] for h in hours), max(h["gust"] for h in hours)
    light, strong = (8, 15) if f else (13, 24)
    out.append(f"**{'Light' if top < light else 'Some' if top < strong else 'Strong'} wind,** up to {round(top)} {w['speed']}. Gusts to {round(max(gust, top))} are possible." + (" Take one more club into it and swing easy." if top >= light else ""))
    low = min(h["temp"] for h in hours)
    if low < (55 if f else 13):
        out.append(f"**Cold at {round(low)}°{w['degrees']}.** The ball flies shorter. Between two clubs, take the longer one.")
    if max(h["temp"] for h in hours) > (86 if f else 30):
        out.append("**Hot.** Drink on every tee, and expect the ball to fly a little farther.")
    out.append(f"**Sunrise {hour_name(plan.clock(w['sunrise']), book.course.units)}, sunset {hour_name(plan.clock(w['sunset']), book.course.units)}.**")
    return out
