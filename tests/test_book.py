"""Checks that need no web access. Run: python -m unittest discover tests"""
import json
import math
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "yardage-book")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

from ybook import fetch, geo, ink, make, osm, plan  # noqa: E402
from ybook.pages import H, TEXT, Book, W, two_rows  # noqa: E402

YD = geo.YARD


def ring(x, y, rx, ry, n=20):
    return [(x + rx * math.cos(a / n * 2 * math.pi), y + ry * math.sin(a / n * 2 * math.pi)) for a in range(n)]


def made_up_course(holes=18):
    """Holes that run north, side by side, with a fairway, a bunker right of it and a green that falls south."""
    data = {"name": "Test Links", "id": "way/1", "origin": [-121.0, 36.0], "box": [-200, -200, 3000, 700], "units": "yd", "holes": [], "shapes": [],
            "tags": {}, "photo": None, "heights": None, "sea": None, "notes": [], "fetched": "2026-01-01"}
    for n in range(1, holes + 1):
        par = {0: 5, 1: 3}.get(n % 4, 4)
        length, x = {3: 150, 4: 360, 5: 480}[par], n * 150
        green = ring(x, length, 11, 14)
        data["holes"].append({"n": n, "par": par, "hcp": None, "line": [(x, 0), (x, length)], "green": green, "mid": (x, length), "drawn": True,
                              "tees": [[(x - 4, -8), (x + 4, -8), (x + 4, 8), (x - 4, 8)]]})
        data["shapes"].append({"kind": "green", "pts": green})
        if par > 3:
            data["shapes"].append({"kind": "fairway", "pts": [(x - 16, 110), (x + 16, 110), (x + 16, length - 20), (x - 16, length - 20)]})
        data["shapes"].append({"kind": "bunker", "pts": ring(x + 24, 200, 6, 8, 10)})
    return data


def made_up_book(data):
    holes = {}
    for h in data["holes"]:
        yards = round(geo.path_length(h["line"]) / YD)
        holes[str(h["n"])] = {"par": h["par"], "hcp": h["n"], "yards": {"White": yards}, "title": "Middle of the green.", "note": "A straight hole with sand on the right.",
                              "aim": "Left half of the fairway.", "ok": "Short.", "never": "The bunker on the right.", "ok_at": "short"}
    return {"course": "Test Links", "players": ["Sam"], "player": {"name": "Sam", "index": 14.2}, "main_tee": "White", "tees": [{"name": "White", "rating": 71.0, "slope": 125}],
            "clubs": [{"name": n, "yards": y} for n, y in (("Driver", 240), ("3-wood", 215), ("5-iron", 180), ("7-iron", 158), ("9-iron", 134), ("PW", 120), ("54°", 90))],
            "rules": [{"title": "Stay below the hole.", "text": "Every green falls toward you."}], "holes": holes}


def course_with_hills(data, book, slope=.03):
    """The ground rises to the north by `slope`, so every green falls toward the player."""
    plane = geo.Plane(*data["origin"])
    w, s, e, n, k = fetch.frame(plane, data["box"])
    rows, cols = int((n - s) / k), int((e - w) / k)
    z = np.repeat(((np.arange(rows)[::-1] + .5) * slope)[:, None], cols, axis=1).astype(np.float32)
    data["heights"] = {"fine": True, "survey": "2020", "credit": "test"}
    return plan.Course(data, {"heights": fetch.Grid(z, w, n, k)}, book)


class Geometry(unittest.TestCase):
    def test_plane_is_exact(self):
        # One second of latitude and longitude at 45 degrees north, from the WGS84 ellipsoid.
        x, y = geo.Plane(10, 45).xy(10 + 1 / 3600, 45 + 1 / 3600)
        self.assertAlmostEqual(x, 21.902, places=2)
        self.assertAlmostEqual(y, 30.869, places=2)

    def test_there_and_back(self):
        p = geo.Plane(-121.95, 36.57)
        lon, lat = p.lonlat(*p.xy(-121.94, 36.56))
        self.assertAlmostEqual(lon, -121.94, places=9)
        self.assertAlmostEqual(lat, 36.56, places=9)

    def test_along_runs_past_both_ends(self):
        line = [(0, 0), (0, 100), (50, 100)]
        self.assertEqual(geo.along(line, -10), (0, -10))
        self.assertEqual(geo.along(line, 120), (20, 100))
        self.assertEqual(geo.along(line, 170), (70, 100))

    def test_turn_is_clockwise(self):
        x, y = geo.turn((0, 1), 90)
        self.assertAlmostEqual(x, 1)
        self.assertAlmostEqual(y, 0)


class Numbers(unittest.TestCase):
    def test_course_handicap(self):
        self.assertEqual(plan.course_handicap(10.0, {"rating": 73.4, "slope": 137}, 72), 14)
        self.assertEqual(plan.course_handicap(10.0, {"rating": 74.9, "slope": 144}, 72), 16)
        self.assertIsNone(plan.course_handicap(None, {"rating": 70, "slope": 113}, 72))

    def test_strokes(self):
        self.assertEqual([plan.gets(20, h) for h in (1, 2, 3, 18)], [2, 2, 1, 1])
        self.assertEqual([plan.gets(5, h) for h in (5, 6)], [1, 0])
        self.assertEqual([plan.gets(-2, h) for h in (16, 17, 18)], [0, -1, -1])
        self.assertEqual(sum(plan.gets(23, h) for h in range(1, 19)), 23)

    def test_wind_words(self):
        north = (0, 1)
        self.assertEqual(plan.wind_words(0, north, 10, 4), ["helps"])
        self.assertEqual(plan.wind_words(180, north, 10, 4), ["into you"])
        self.assertEqual(plan.wind_words(90, north, 10, 4), ["pushes right"])
        self.assertEqual(plan.wind_words(225, north, 10, 4), ["into you", "pushes left"])
        self.assertEqual(plan.wind_words(0, north, 2, 4), ["calm"])

    def test_wind_is_where_it_blows_to(self):
        hours = [{"hour": h, "wind": 10, "from": 270} for h in range(24)]
        for w in plan.windows({"tee_time": "9:00"}, {"hours": hours}):
            self.assertAlmostEqual(w["to"], 90)
            self.assertAlmostEqual(w["speed"], 10)

    def test_left_and_right_of_a_green(self):
        north, east = (0, 1), (1, 0)
        self.assertEqual(plan.where((-5, 0), north), "left")
        self.assertEqual(plan.where((5, -5), north), "front right")
        self.assertEqual(plan.where((0, 5), east), "left")
        self.assertEqual(plan.falls((0, -1), north), ["toward you"])
        self.assertEqual(plan.falls((1, 0), north), ["to the right"])


class Holes(unittest.TestCase):
    def setUp(self):
        self.data = made_up_course()
        self.course = course_with_hills(self.data, made_up_book(self.data))

    def test_tee_stands_at_the_length_of_the_card(self):
        h = self.data["holes"][1]
        spots = plan.tee_spots(self.course, h, {"White": round(360 / YD)})
        self.assertAlmostEqual(geo.dist(spots["White"], h["mid"]), 360, delta=2)
        spots = plan.tee_spots(self.course, h, {"White": 330})  # no tee there
        self.assertAlmostEqual(geo.dist(spots["White"], h["mid"]), 330 * YD, delta=1)

    def test_tee_stays_on_the_tee(self):
        # The card is 8 yards longer than the box allows, so the tee goes to its back edge.
        h = self.data["holes"][1]
        spot = plan.tee_spots(self.course, h, {"White": round(360 / YD) + 16})["White"]
        self.assertTrue(geo.inside(spot, h["tees"][0]))
        self.assertLess(spot[1], -5)

    def test_far_club_beats_two_wedges(self):
        # 200 yards left and a 215 club in the bag: nobody hits two wedges.
        words = {"yards": {"White": 440}}
        h = {**self.data["holes"][3], "par": 5}
        shots = plan.shots(self.course, h, (h["mid"][0], h["mid"][1] - 440 * YD), words)
        self.assertEqual(len(shots), 2)

    def test_shots_reach_the_green(self):
        for n in self.course.holes:
            h = plan.hole(self.course, n)
            shots = h["plans"]["White"]
            self.assertTrue(shots[-1]["last"])
            self.assertEqual(shots[-1]["to"], h["mid"])
            self.assertEqual(len(shots), h["par"] - 2, f"hole {n}")
            for a, b in zip(shots, shots[1:]):
                self.assertEqual(a["to"], b["from"])
            for s in shots[1:]:
                self.assertNotEqual(s["club"], "Driver")

    def test_uphill_plays_longer(self):
        s = plan.hole(self.course, 1)["plans"]["White"][0]
        self.assertEqual(s["real"], round(150 / YD))
        self.assertAlmostEqual(s["plays"] - s["real"], 150 * .03 / YD, delta=1)

    def test_green_slope(self):
        g = plan.hole(self.course, 2)["green"]
        self.assertAlmostEqual(g["tilt"], 3.0, delta=.1)
        self.assertEqual(g["falls"], ["toward you"])
        self.assertGreater(g["high"][1], g["low"][1])
        self.assertEqual((g["front"], g["back"]), (round(-14 / YD), round(14 / YD)))

    def test_bunker_is_on_the_right(self):
        found = [x for x in plan.hole(self.course, 2)["hazards"] if x["kind"] == "bunker"]
        self.assertTrue(found)
        self.assertEqual(found[0]["side"], -1)
        self.assertFalse(found[0]["carry"])
        self.assertAlmostEqual(found[0]["yards"], 194 / YD, delta=3)

    def test_own_clubs_win(self):
        self.course.book["holes"]["2"]["shots"] = ["5-iron", "auto"]
        shots = plan.hole(self.course, 2)["plans"]["White"]
        self.assertEqual(shots[0]["club"], "5-iron")
        self.assertAlmostEqual(shots[1]["real"], 394 - 180, delta=2)

    def test_dry_and_wet(self):
        plane = geo.Plane(*self.data["origin"])
        with tempfile.TemporaryDirectory() as folder:
            data = {}
            # The shore runs north. Water lies on its right, which is the east.
            fetch.sea_mask([{"kind": "coast", "pts": [(500, -900), (500, 200), (500, 1500)]}], (0, 0, 1000, 600), plane, folder, data)
            self.course.grids["sea"] = fetch.grids(folder, data)["sea"]
        self.assertTrue(self.course.in_sea((700, 300)))
        self.assertFalse(self.course.in_sea((300, 300)))


class Map(unittest.TestCase):
    def element(self, i, tags, pts):
        return {"type": "way", "id": i, "tags": tags, "geometry": [{"lon": x, "lat": y} for x, y in pts]}

    def test_numbers_in_many_spellings(self):
        for tags, want in (({"ref": "7"}, (7, "")), ({"ref": "A3"}, (3, "A")), ({"name": "Black - 1"}, (1, "Black")), ({"ref": "12", "golf:course:name": "Old"}, (12, "Old")),
                           ({"name": "West Hole 2"}, (2, "West"))):
            self.assertEqual(osm.number_of(tags, False), want)

    def test_two_courses_with_the_same_numbers(self):
        elements = [self.element(1, {"leisure": "golf_course", "name": "Club"}, [(0, 0), (.03, 0), (.03, .03), (0, .03), (0, 0)])]
        for c, x in ((0, .002), (1, .02)):
            for n in range(1, 10):
                y = .002 + n * .0005
                elements.append(self.element(10 + c * 20 + n, {"golf": "hole", "ref": str(n), "par": "4"}, [(x, y), (x + .003, y)]))
        plane = geo.Plane(.015, .015)
        found, _ = osm.courses_in(elements, plane, osm.shapes_of(elements, plane))
        self.assertEqual([len(s["holes"]) for s in found], [9, 9])
        self.assertEqual(len({s["name"] for s in found}), 2)

    def test_the_last_holes_can_be_missing(self):
        def notes(numbers):
            elements = [self.element(1, {"leisure": "golf_course", "name": "Club"}, [(0, 0), (.03, 0), (.03, .03), (0, .03), (0, 0)])]
            for n in numbers:
                y = .002 + n * .0005
                elements.append(self.element(10 + n, {"golf": "hole", "ref": str(n), "par": "4"}, [(.002, y), (.005, y)]))
            with tempfile.TemporaryDirectory() as folder, mock.patch.object(osm, "download", return_value=elements), mock.patch.object(fetch, "heights"):
                return " ".join(n for n in fetch.course("way/1", folder, aerial=False)["notes"] if n.startswith("Not on the map"))
        self.assertIn("[11, 12, 13, 14, 15, 16, 18]", notes([*range(1, 11), 17]))
        self.assertIn("[17, 18]", notes(range(1, 17)))
        for whole in (9, 12, 18):
            self.assertEqual(notes(range(1, whole + 1)), "")

    def test_a_line_from_green_to_tee_is_turned(self):
        green, tee = ring(0, 300, 10, 10), ring(0, 0, 5, 5)
        self.assertEqual(osm.from_tee([(0, 300), (0, 0)], [tee], [green]), [(0, 0), (0, 300)])


class Print(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ink.load_fonts()

    def build(self, holes):
        from pypdf import PdfReader
        data = made_up_course(holes)
        course = course_with_hills(data, made_up_book(data))
        with tempfile.TemporaryDirectory() as folder:
            book = Book(course, None, folder)
            files = make.build(book, folder)
            return book, [[(float(p.mediabox.width), float(p.mediabox.height), p.extract_text()) for p in PdfReader(f).pages] for f in files]

    def test_whole_book(self):
        book, (phone, letter, a4) = self.build(18)
        self.assertEqual(book.problems, [])
        self.assertEqual(len(phone), 48)
        self.assertEqual(len(letter), 2 + 24)
        self.assertAlmostEqual(letter[0][0], 612, delta=1)
        self.assertAlmostEqual(a4[0][0], 595.3, delta=1)
        self.assertLessEqual(book.scale, 1000 / 480, "green maps must stay under the limit of Rule 4.3a")
        self.assertLessEqual(W, 4.25 * 25.4)
        self.assertLessEqual(H, 7 * 25.4)

    def test_cover_with_photo_and_logo(self):
        from PIL import Image, ImageDraw
        from ybook import maps
        data = made_up_course(4)
        with tempfile.TemporaryDirectory() as folder:
            Image.new("RGB", (1200, 800), "#6a9a5b").save(os.path.join(folder, "photo.jpg"))
            logo = Image.new("RGB", (300, 300), "white")
            ImageDraw.Draw(logo).ellipse((40, 40, 260, 260), outline="#0b2a6b", width=30)
            logo.save(os.path.join(folder, "logo.jpg"))
            stamp = np.asarray(maps.stamp(os.path.join(folder, "logo.jpg")))
            self.assertLess(stamp[stamp.shape[0] // 2, stamp.shape[1] // 2, 3], 20, "white inside a logo must stay see-through")
            self.assertGreater(stamp[stamp.shape[0] // 2, 5, 3], 200, "the dark ring must print")
            b = made_up_book(data)
            b["cover"] = {"photo": "photo.jpg", "logo": "logo.jpg", "credit": "Photo: Someone, CC BY 4.0, Wikimedia Commons"}
            book = Book(course_with_hills(data, b), None, folder)
            files = make.build(book, folder, ("letter",))
            from pypdf import PdfReader
            self.assertIn("Someone", PdfReader(files[0]).pages[0].extract_text())
            self.assertEqual(book.problems, [])

    def test_a_map_lies_above_its_plan(self):
        for holes in (9, 18):
            data = made_up_course(holes)
            names = [n for n, _ in Book(course_with_hills(data, made_up_book(data)), None, "").order()]
            self.assertEqual(len(names) % 4, 0)
            self.assertEqual(names[-1], "back cover")
            for n in range(1, holes + 1):
                k = names.index(f"hole {n} map")
                self.assertEqual(k % 2, 1, "a map is the back of a leaf")
                self.assertEqual(names[k + 1], f"hole {n} plan")

    def test_putting_page_keeps_to_one_system(self):
        from pypdf import PdfReader
        for units, right, wrong in (("yd", "30 feet", "metres"), ("m", "9 metres", "feet")):
            data = made_up_course(4)
            data["units"] = units
            with tempfile.TemporaryDirectory() as folder:
                files = make.build(Book(course_with_hills(data, made_up_book(data)), None, folder), folder, ("letter",))
                page = next(t for t in (p.extract_text() for p in PdfReader(files[0]).pages) if "Putting cheat sheet" in t)
            self.assertIn(right, page)
            self.assertNotIn(wrong, page)
            self.assertEqual("inches" in page, units == "yd")

    def test_titles_break_after_a_sentence(self):
        self.assertEqual(two_rows("Forget the flag. Hit the middle.", 83, 20.7), ["Forget the flag.", "Hit the middle."])
        self.assertEqual(two_rows("Go left.", 83, 20.7), ["Go left."])

    def test_too_much_text_is_reported(self):
        data = made_up_course(4)
        b = made_up_book(data)
        b["holes"]["2"]["note"] = "This note is far too long for the page. " * 28
        with tempfile.TemporaryDirectory() as folder:
            book = Book(course_with_hills(data, b), None, folder)
            make.build(book, folder, ("letter",))
        self.assertTrue(any("hole 2 plan" in p for p in book.problems), book.problems)


class Files(unittest.TestCase):
    def test_example_and_docs(self):
        root = os.path.dirname(os.path.dirname(SKILL))
        with open(os.path.join(root, "examples", "pebble-beach", "book.json"), encoding="utf-8") as f:
            b = json.load(f)
        self.assertEqual(sum(h["par"] for h in b["holes"].values()), 72)
        self.assertEqual(sum(h["yards"]["Gold"] for h in b["holes"].values()), 6472)
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        head = re.match(r"^---\nname: ([a-z-]+)\ndescription: \"(.+?)\"\n", text)
        self.assertEqual(head[1], "yardage-book")
        self.assertLessEqual(len(head[2]), 1024)
        for path in re.findall(r"`(references/[\w-]+\.md)`", text):
            self.assertTrue(os.path.exists(os.path.join(SKILL, path)), path)

    def test_braces_in_strings(self):
        for key, value in TEXT.items():
            if isinstance(value, str):
                for name in re.findall(r"{(\w+)}", value):
                    self.assertIn(name, {"tee", "units", "unit", "day", "read", "speed", "name", "index", "list", "n"}, key)


if __name__ == "__main__":
    unittest.main()
