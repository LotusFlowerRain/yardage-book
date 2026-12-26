"""Prints the facts of each hole, and finds mistakes in a book before it is printed."""
from .geo import dist, to_ring
from .ink import width
from .plan import course_handicap, gets, hole


def shape(book, data):
    """Stops early with a clear message when book.json cannot be used."""
    wrong = []
    tees = [t.get("name") for t in book.get("tees") or []]
    if not isinstance(book.get("holes", {}), dict):
        raise SystemExit("book.json: holes must look like {\"1\": {...}, \"2\": {...}}.")
    for n, h in book.get("holes", {}).items():
        if not n.isdigit() or int(n) not in {x["n"] for x in data["holes"]}:
            wrong.append(f"hole {n} is not on the map of this course")
        for t, v in (h.get("yards") or {}).items():
            if t not in tees:
                wrong.append(f"hole {n}: '{t}' is not one of the tees {tees}")
            elif not isinstance(v, (int, float)):
                wrong.append(f"hole {n}: the length for {t} must be a number")
    if book.get("main_tee") and book["main_tee"] not in tees:
        wrong.append(f"main_tee '{book['main_tee']}' is not one of the tees {tees}")
    names = [c.get("name") for c in book.get("clubs") or []]
    for n, h in book.get("holes", {}).items():
        s = h.get("shots") or {}
        for club in [c for v in (s.values() if isinstance(s, dict) else [s]) for c in v]:
            if club.lower() not in ["auto", *(str(x).lower() for x in names)]:
                wrong.append(f"hole {n}: '{club}' is not in clubs {names}")
    if wrong:
        raise SystemExit("book.json needs a fix:\n - " + "\n - ".join(wrong[:20]))


def facts(course, weather, only=None):
    b = course.book
    unit = "yd" if course.units == "yd" else "m"
    print(f"{b.get('course') or course.data['name']}, distances in {unit}, seen from the {course.main or 'first'} tee.")
    print("The numbers are measured on the map. 'left' and 'right' are as the player sees them.")
    par = sum(hole(course, n)["par"] for n in course.holes)
    main = next((t for t in course.tees if t["name"] == course.main), None)
    hc = (b.get("player") or {}).get("course_handicap", course_handicap((b.get("player") or {}).get("index"), main, par))
    level = course.height(next(iter(course.holes.values()))["mid"])
    if level and level > 450:
        feet = level / .3048
        print(f"The course lies {round(feet, -2):,.0f} feet above the sea: the ball flies about {feet * .0012:.0f} percent farther than at sea level.")
    if hc is not None:
        print(f"Course handicap from this tee: {hc}")
    for n in sorted(course.holes):
        if only and n not in only:
            continue
        h = hole(course, n, weather)
        g = h["green"]
        card = (h["words"].get("yards") or {}).get(h["main"])
        print(f"\nHOLE {n}  par {h['par']}" + (f"  hcp {h['hcp']}" if h["hcp"] else "") + (f"  {card} on the card," if card else " ") + f" {h['map_length']} on the map"
              + (f"  strokes: {gets(hc, h['hcp'], 9 if len(course.holes) == 9 else 18)}" if hc is not None and h["hcp"] else ""))
        for line in tee_doubt(course, h):
            print("  NOTE", line)
        if h["bend"]:
            print(f"  bends {'right' if h['bend'] > 0 else 'left'} by {abs(h['bend'])} degrees, corner at {dist(h['way'][0], h['way'][1]) / course.u:.0f}")
        for name, shots in h["plans"].items():
            text = " > ".join(f"{s['club'] or 'shot'} {s['real']}" + (f" (plays {s['plays']})" if s["last"] else f" [fairway {s['wide']} wide" + (", trouble close" if s["danger"] >= 30 else "") + "]") for s in shots)
            print(f"  {name}: {text}")
        for x in h["hazards"][:6]:
            print(f"  {x['kind']} {'carry' if x['carry'] else 'reached at'} {x['yards']}{'' if x['carry'] or x['past'] - x['yards'] < 4 else ', past it at ' + str(x['past'])}, " + ("on the line" if x["gap"] == 0 else f"{x['gap']} {'left' if x['side'] > 0 else 'right'} of the line"))
        a, z = course.height(h["tees"][h["main"]]), course.height(h["mid"])
        if a is not None and z is not None and abs(z - a) > 2:
            print(f"  green is {abs(z - a) / .3048:.0f} feet {'above' if z > a else 'below'} the tee")
        print(f"  green: {g['back'] - g['front']} deep, {g['wide']} wide, front {g['front']}, back +{g['back']}"
              + (f"; around it: {', '.join(sorted({(q['kind'] + ' ' + q['where']).strip() for q in g['around']}))}" if g["around"] else ""))
        if g.get("tilt") is not None:
            print(f"  green slope: average {g['tilt']}%, falls {' and '.join(g['falls']) or 'nowhere in particular'}, {g['drop']} feet from high to low")
        for w in h["wind"]:
            print(f"  wind {w['from']:.0f}-{w['until']:.0f}h: {round(w['speed'])}, {', '.join(w['words'])}")


def tee_doubt(course, h):
    """Says so when the main tee does not stand on a tee of the map."""
    spot, pads = h["tees"][h["main"]], course.holes[h["n"]]["tees"]
    if not (h["words"].get("yards") or {}).get(h["main"]) or any(to_ring(spot, [tuple(p) for p in r]) < 6 for r in pads):
        return []
    return [f"hole {h['n']}: no tee on the map fits the card, so the {h['main']} tee stands where the distance is right. Look at the picture."]


def book(bk):
    """Mistakes that a look at the pages does not show."""
    out, b, u = [], bk.b, "yd" if bk.course.units == "yd" else "m"
    for h in bk.holes:
        w, n = h["words"], h["n"]
        gone = [k for k in ("title", "note", "aim", "ok", "never", "ok_at") if not w.get(k)]
        if gone:
            out.append(f"hole {n}: missing {', '.join(gone)}")
        cards = w.get("yards") or {}
        if not cards:
            out.append(f"hole {n}: no yards from the scorecard, the map says {h['map_length']} {u}")
        for t in bk.course.tees:
            if cards and t["name"] not in cards:
                out.append(f"hole {n}: no length for the {t['name']} tee")
        for t, spot in h["tees"].items():
            card = cards.get(t)
            if card:
                straight = dist(spot, h["mid"]) / bk.course.u
                if straight > card * 1.06 + 5:
                    out.append(f"hole {n}: the card says {card} {u} from {t}, but the green is {straight:.0f} {u} away on the map. Wrong hole, or a changed one?")
        out += tee_doubt(bk.course, h)
        for s in h["plans"][h["main"]]:
            if not s["last"] and s["danger"] >= 60 and not w.get("shots"):
                out.append(f"hole {n}: {s['club']} {s['real']} lands close to trouble. Choose the clubs with \"shots\"")
        for t, shots in h["plans"].items():
            s = shots[-1]
            if w.get("shots") and s["club"] and abs(bk.course.length_of(s["club"]) - s["plays"]) > (12 if s["plays"] > 60 else 60) and (t == h["main"] or s["plays"] > bk.course.length_of(s["club"])):
                out.append(f"hole {n}, {t}: the last shot plays {s['plays']} {u}, but the {s['club']} goes {bk.course.length_of(s['club'])}")
        for s in w.get("labels") or []:
            if width(s["text"], "i", 10.6) > 40:
                out.append(f"hole {n}: the label '{s['text']}' is too long")
    hcps = [h["hcp"] for h in bk.holes if h["hcp"]]
    if hcps and len(hcps) != len(set(hcps)):
        out.append("two holes have the same handicap number (hcp)")
    if hcps and len(hcps) != len(bk.holes):
        out.append("some holes have no handicap number (hcp)")
    if not bk.course.clubs:
        out.append("no clubs, so the book shows distances only")
    text = " ".join(str(v) for h in bk.holes for v in h["words"].values())
    if "\u2014" in text:
        out.append("there are long dashes in the text, commas read better on a small page")
    if not b.get("rules"):
        out.append("no rules for the page 'Rules for today'")
    return out
