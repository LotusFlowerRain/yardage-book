---
name: yardage-book
description: "Make a personal, printable golf yardage book for any course in the world: every hole from above with shot lines, carries and hazards, green slope maps, plays-like distances, a plan with the player's own clubs, the wind for the day, scorecard, and print-ready PDFs in Letter and A4. Use it whenever someone is about to play a golf course and wants a yardage book, course guide, hole-by-hole strategy, caddie notes, pin or green maps, a game plan, or a golf gift, even if they never say 'yardage book', for example 'I play Bethpage on Saturday, help me prepare', 'which club off each tee at Torrey Pines', or 'make something nice for my dad's round at St Andrews'. Also for 码数册, 球场攻略, 果岭图, 下场攻略, libro de yardas, carnet de parcours, Birdiebook. Not for tee time bookings, swing lessons, or handicap questions on their own."
metadata:
  version: "1.1.2"
  updated: "2026-12-31"
---

# Yardage Book

Make the book a good caddie would write for one player, one course and one day. It gets printed, stapled at the top, and lives in a back pocket.

The scripts do everything that can be measured: maps, distances, hills, green slopes, wind, layout, printing. You do what needs judgment: the scorecard, the research, and the few words on each hole. **Never type a distance, slope or bearing that a script or the scorecard did not give you.** The player will swing at that number.

## 1. Ask once, then work

Ask for these in one message. Start with what you have, and use the default for the rest, because a book with a guess marked as a guess is worth more than a long interview.

| Ask | Default |
|---|---|
| Course, and which one if the club has several | must know |
| Tee they play | the one that fits their driver, about 28 times its length in total |
| Date and tee time | leave empty, the wind circles stay blank to draw in |
| Clubs with their usual distances | ask for driver, 7-iron and a wedge, fill the gaps evenly, set `"guess": true` |
| Handicap index | leave out, the book then shows no strokes |
| Names for the cover and scorecard | leave out |
| Paper: Letter or A4 | both |

## 2. Get the course

`yardage.py` is in the `scripts` folder of this skill. It needs Python 3.10 or newer. On a Mac the built-in `python3` can be older than that.

```
python -m pip install numpy pillow reportlab pypdfium2
python scripts/yardage.py find "Pebble Beach"
python scripts/yardage.py fetch relation/3741806 pebble
```

Put the work folder (`pebble`) where the person can open it, not inside the skill. `fetch` takes two to six minutes, because the free map servers are slow. Run it in the background if you can, and do step 3 meanwhile.

Read what `fetch` prints. It says which course it took, which holes are missing, and whether there is an aerial photo and a green survey. In the USA you usually get both. Elsewhere the holes are drawn from the map, and the greens have a grid to draw on. Say this early, so that nobody expects slope arrows in Scotland.

If the web is blocked, a hole is missing, or the wrong course comes back, read `references/data-sources.md`.

## 3. Get the scorecard

Length per tee, par and handicap (stroke index) of every hole, rating and slope. Sources in this order: a photo of the card from the player, the course's own website, a second site to compare. When the card is a PDF or a picture, look at it as a picture (`pypdfium2` turns a PDF page into one), because its columns get mixed up as plain text. Then compare the total with the printed total. If you cannot find it, leave `yards` empty and say so: the book then uses the map's length. Do not fill gaps from memory.

Fill in `book.json` in the work folder. `fetch` made it with the holes already in it. All fields are in `references/book-json.md`, read it before you write.

Then print the facts:

```
python scripts/yardage.py facts pebble
```

If a hole is very different on the card and on the map, or `facts` prints a NOTE, the map may have the holes in another order, or the hole was changed. Sort that out before you write a word about it.

## 3b. Dress the cover

The cover has a photo of the course across the top, the club's logo, and the name. Find a free photo:

```
python scripts/yardage.py photos "Pebble Beach Golf Links"
python scripts/yardage.py photo pebble "File:Pebble Beach 18th hole.jpg"
```

`photos` lists pictures from Wikimedia Commons, which anyone may print as long as the photographer is named. Open a few of the `look` links and pick the shot the course is known for: the island green, the cliff hole, the bridge. A wide view beats people posing. `photo` saves it and writes the credit into `book.json`, and the cover prints that credit. If Commons has nothing, skip it: the cover then uses the aerial photo or the map.

For the logo, a picture the player gives you is best. Otherwise the club's Wikipedia article or its own website usually has one. Save it in the work folder and set `cover.logo` (and `cover.wordmark` for a wide lettering logo). Any colours work: the book prints it in one light colour, so a PNG or a JPEG on white is fine, an SVG is not. A logo belongs to the club, so it is fine in the player's own copy, but leave it out of anything you publish.

Then build once (step 6) and look at the maps, before you write anything. Trees on a corner, canyons, and the real size of a bunker are only in the picture.

## 4. Find out what locals know

Look for the course's own hole notes, its professionals, caddies, and recent visitors. You want what a map cannot show: a blind shot and what to aim at, which side kicks where, a tree that blocks, rebuilt greens, local rules, what people always get wrong. Two or three good sources are enough.

- Write it in your own words and list who said it under `sources`. Hole notes on websites belong to their writers.
- Use a landmark only when a source or the photo shows it. An invented "aim at the church" is worse than nothing.
- If a green was rebuilt after the survey year, put that in `warning` on the hole.
- When a source and the numbers disagree, for example about which way a green falls, do not pick one in silence. Greens fool the eye and surveys get old. Say it in `warning` and in your last message.
- When you find nothing, write from the facts. That is still a good book.

## 5. Write the holes

Read `references/writing.md` first. It has the length limits, the voice, and how to choose a club. In short, for each hole:

- `title`: the one thought to stand over the ball with. "Forget the flag. Hit the middle."
- `note`: two sentences, what the hole does and why the plan is what it is.
- `aim`, `ok`, `never`: a target, the side where a miss costs nothing, the one place not to go.
- `ok_at`: the same miss for the map, such as `short left`. Look at the picture afterwards: it must not be in a bunker.
- `shots`: clubs for the main tee, only where you want something else than the script chose.

Also write `rules`: five or six rules for this course that a nervous player can remember. Add a personal touch where it fits: a photo stop, animals to look out for, the bet between friends.

Write in the language of the player. For anything but English, translate the fixed words with `strings`.

## 6. Build it and look at every page

```
python scripts/yardage.py build pebble
```

Fix what it lists. Then open every picture in the `look` folder, two holes on each, really look, and build again until you would be happy to pay for it:

- Does the white line follow the hole, and does each ball land on short grass?
- Is the tee on the right tee, and is the green the right green?
- Do words and map agree about left and right? This is the mistake that costs shots.
- Do labels cover each other? Move them with `labels` and `hazards`.
- Do the arrows on the green agree with what you wrote about putts?

## 7. Hand it over

Give them `print-letter.pdf` or `print-a4.pdf` for the printer and `yardage-book.pdf` for the phone. In a few lines, tell them:

- Print at 100%, both sides, **flip on short edge**. Page 1 is a size test, print that and sheet 1 first. Cut, stack, staple twice at the top.
- What is a guess or missing: clubs you filled in, holes you could not verify, no slope survey, rebuilt greens.
- For a round with a forecast, build again the evening before.
- The paper book fits the size limits of Rule 4.3a. Some competitions only allow books they approve, so a competitor should ask.

## Things to keep in mind

- **Names, tee times and club distances stay in the work folder.** Only the course's position goes to the map and weather servers.
- **Photos only from `yardage.py photos`, or from the player.** Other photos on the web have owners. Keep the credit that `photo` writes.
- Keep the credits page. OpenStreetMap asks for it.
