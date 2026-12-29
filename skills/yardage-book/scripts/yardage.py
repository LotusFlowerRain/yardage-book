#!/usr/bin/env python3
"""Yardage book for any golf course.

  yardage.py find "Course name"            courses with that name, with their ids
  yardage.py find --near 36.57,-121.95     courses around a place
  yardage.py fetch way/123 FOLDER          map, photo and heights of a course
  yardage.py facts FOLDER                  the numbers of every hole, to write the plan from
  yardage.py photos "Course name"          free photos of the course for the cover (Wikimedia Commons)
  yardage.py photo FOLDER "File:..."       put one of them on the cover, with its credit
  yardage.py build FOLDER                  the PDFs, a check, and pictures of all pages
"""
import argparse
import json
import os
import sys

if sys.version_info < (3, 10):
    raise SystemExit("This needs Python 3.10 or newer, and this is %d.%d. Get a new one from python.org." % sys.version_info[:2])
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

MISSING = []
for module, package in (("numpy", "numpy"), ("PIL", "pillow"), ("reportlab", "reportlab"), ("pypdfium2", "pypdfium2")):
    try:
        __import__(module)
    except ImportError:
        MISSING.append(package)
if MISSING:
    raise SystemExit(f"Please install first: {sys.executable} -m pip install {' '.join(MISSING)}")

from ybook import checks, fetch, make, osm, photos, plan  # noqa: E402
from ybook.pages import Book  # noqa: E402


def cmd_find(a):
    near = tuple(float(v) for v in a.near.split(",")) if a.near else None
    if not a.name and not near:
        raise SystemExit("Give a name or --near LAT,LON.")
    found = osm.find(" ".join(a.name) or None, near, a.km)
    for r in found:
        print(f"{r['id']:<20} {r['name']}  |  {r['place'] or '?'}  |  {r['lat']:.4f}, {r['lon']:.4f}  {r['site']}")
    if not found:
        print("Nothing found. Try fewer words, the local spelling, or --near LAT,LON.")


def cmd_fetch(a):
    patch = None
    if a.patch:
        with open(a.patch, encoding="utf-8") as f:
            patch = json.load(f)
    c = fetch.course(a.id, a.folder, a.course, patch, not a.no_photo, a.units)
    book = os.path.join(a.folder, "book.json")
    if not os.path.exists(book):
        fetch.save(a.folder, "book.json", starter(c))
    print(f"{c['name']}: {len(c['holes'])} holes, distances in {'yards' if c['units'] == 'yd' else 'metres'}")
    print("Aerial photo:", "yes" if c["photo"] else "no, the maps are drawn")
    print("Green slopes:", f"yes, survey {c['heights']['survey']}" if c["heights"] and c["heights"]["fine"] else "no")
    for note in c["notes"]:
        print("NOTE", note)
    if c["tags"].get("website"):
        print("Website:", c["tags"]["website"])
    print(f"Next: fill in {book}")


def starter(c):
    """An empty book.json with everything the map already knows."""
    return {
        "course": c["name"], "date": "", "tee_time": "", "units": c["units"], "players": [],
        "player": {"name": "", "index": None}, "main_tee": "", "tees": [], "clubs": [], "card_source": "",
        "rules": [], "holes": {str(h["n"]): {"par": h["par"], "hcp": h["hcp"], "yards": {}, "title": "", "note": "", "aim": "", "ok": "", "never": "", "ok_at": ""} for h in c["holes"]},
    }


def open_book(folder, forecast=True):
    data = fetch.load(folder, "course.json")
    book = fetch.load(folder, "book.json")
    checks.shape(book, data)
    course = plan.Course(data, fetch.grids(folder, data), book)
    weather = fetch.load(folder, "weather.json", {}) or None
    day = book.get("date")
    if day and forecast:
        weather = fetch.weather(folder, day, course.units) or (weather if weather and weather.get("day") == day else None)
    elif weather and weather.get("day") != day:
        weather = None
    return course, weather


def cmd_facts(a):
    course, weather = open_book(a.folder)
    checks.facts(course, weather, [int(n) for n in a.holes.split(",")] if a.holes else None)


def cmd_photos(a):
    found = photos.find(" ".join(a.name), a.more or "")
    for r in found[:a.limit]:
        print(f"{r['file']}\n    {r['w']}x{r['h']}  {r['license']}  by {r['by'] or '?'}\n    look: {r['look']}")
    if not found:
        print("No free photos found. Try the club's name in other words, or build without one: the cover then uses the aerial photo or the map.")


def cmd_photo(a):
    path, credit = photos.take(a.folder, a.file)
    print(f"Saved {path}\n{credit}\nOpen the picture and check that it shows this course.")


def cmd_build(a):
    course, weather = open_book(a.folder, not a.keep_forecast)
    book = Book(course, weather, a.folder)
    files = make.build(book, a.folder, ("letter", "a4") if a.paper == "both" else (a.paper,))
    look = os.path.join(a.folder, "look")
    os.makedirs(look, exist_ok=True)
    for old in os.listdir(look):
        if old.endswith(".png"):
            os.remove(os.path.join(look, old))
    pictures = make.previews(files[0], look)
    print("\n".join(files))
    print(f"{book.pages} pages, {book.sheets} sheets of paper plus the size test")
    problems = checks.book(book) + book.problems
    print(f"\n{len(problems)} things to fix:" if problems else "\nThe check found no problems.")
    for p in problems:
        print(" -", p)
    print("\nNow look at every page, the check cannot see everything:")
    print("\n".join(pictures))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="command", required=True)
    f = s.add_parser("find", help="find a course")
    f.add_argument("name", nargs="*")
    f.add_argument("--near", help="LAT,LON")
    f.add_argument("--km", type=float, default=5)
    f.set_defaults(run=cmd_find)
    f = s.add_parser("fetch", help="download map, photo and heights")
    f.add_argument("id", help="such as way/123, from find")
    f.add_argument("folder")
    f.add_argument("--course", help="which course, when the place has several")
    f.add_argument("--patch", help="a JSON file with holes that the map does not have")
    f.add_argument("--units", choices=["yd", "m"])
    f.add_argument("--no-photo", action="store_true")
    f.set_defaults(run=cmd_fetch)
    f = s.add_parser("facts", help="print the numbers of the holes")
    f.add_argument("folder")
    f.add_argument("--holes", help="such as 1,2,3")
    f.set_defaults(run=cmd_facts)
    f = s.add_parser("photos", help="free cover photos of a course")
    f.add_argument("name", nargs="+")
    f.add_argument("--more", help="extra search words, such as '7th hole'")
    f.add_argument("--limit", type=int, default=15)
    f.set_defaults(run=cmd_photos)
    f = s.add_parser("photo", help="use one photo on the cover")
    f.add_argument("folder")
    f.add_argument("file", help="such as 'File:Pebble Beach 18th hole.jpg'")
    f.set_defaults(run=cmd_photo)
    f = s.add_parser("build", help="make the PDFs")
    f.add_argument("folder")
    f.add_argument("--paper", choices=["letter", "a4", "both"], default="both")
    f.add_argument("--keep-forecast", action="store_true", help="do not ask for a new forecast")
    f.set_defaults(run=cmd_build)
    a = p.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
