# book.json

`fetch` creates this file with the holes in it. Everything is optional except where noted, and the book gets better with every field.

## Contents

- [The round](#the-round)
- [Clubs and tees](#clubs-and-tees)
- [Holes](#holes)
- [Pages with your own words](#pages-with-your-own-words)
- [Cover](#cover)
- [Another language](#another-language)

## The round

```json
{
  "course": "Pebble Beach",
  "date": "2027-03-14",
  "tee_time": "9:10",
  "units": "yd",
  "players": ["Sam", "Alex"],
  "player": {"name": "Sam", "index": 14.2},
  "main_tee": "Gold",
  "map": "aerial"
}
```

- `date` as year-month-day. With a date in the next 15 days the build asks for the forecast. `tee_time` on a 24 hour clock.
- `units`: `yd` or `m`. All lengths in this file are in that unit, clubs too.
- `player` is the person the plan is for. `index` is the handicap index. The course handicap comes from rating and slope. To set it yourself use `"course_handicap": 14`.
- `main_tee` is the tee of the plan, the red tags and the white line.
- `map`: `drawn` replaces the aerial photo with a drawn map.

## Clubs and tees

```json
{
  "clubs": [
    {"name": "Driver", "yards": 235},
    {"name": "7-iron", "yards": 150},
    {"name": "56°", "yards": 80, "guess": true}
  ],
  "clubs_note": "At this altitude everything goes 6 percent farther. The plan uses the numbers under Today.",
  "tees": [
    {"name": "Blue", "rating": 74.9, "slope": 144},
    {"name": "Gold", "rating": 73.4, "slope": 137, "color": "#e2b03a"}
  ],
  "card_source": "course website, December 2026"
}
```

- `yards` is the full distance of a normal shot, with roll for driver and woods. The field has this name for metres as well.
- `today` on a club replaces its distance in the plan and fills in the column "Today".
- `guess` marks a distance that you filled in. The page shows it in red.
- Call the driver "Driver". The plan never uses it from the ground.
- Tees from the longest to the shortest, four at most. Common names have a color. Others need `color`.

## Holes

```json
{
  "holes": {
    "8": {
      "par": 4, "hcp": 4,
      "yards": {"Blue": 416, "Gold": 388, "White": 364},
      "title": "Stop at the cliff. Then go for glory.",
      "note": "Blind, uphill tee shot. The fairway ends at a cliff, so no driver.",
      "aim": "Tee: left-center. Shot 2: left half of the green.",
      "ok": "Left, on the fairway side.",
      "never": "Short or right: it's gone.",
      "putts": "Steep back to front. Stay below the hole.",
      "ok_at": "left",
      "shots": ["3-hybrid", "5-iron"],
      "labels": [{"text": "Cliff and ocean", "side": "right", "at": 290, "off": 45}],
      "hazards": [{"text": "fairway ends 231", "side": "left", "at": 231, "off": 20}],
      "warning": "Rebuilt 2022. Arrows show an older survey: trust the tilt, not the details."
    }
  }
}
```

- `hcp` is the number of the hole on the card, 1 for the hardest.
- `ok_at`: any mix of `short`, `long`, `left`, `right`, as the player sees the green. Or a place: `{"side": "left", "at": 300, "off": 20}`.
- `shots`: clubs for the main tee, the last one is the shot to the green. Write `"auto"` to let the script pick that club from the distance, for example `["3-wood", "auto"]`. The other tees follow by themselves and aim at the same spots. To choose them too: `{"Blue": ["Driver", "PW"], "Gold": ["3-wood", "PW"]}`.
- `at` is the distance from the main tee along the hole, `off` how far to the side of its line. This is the same for `labels`, `hazards` and `ok_at`.
- `labels`: names on the map, such as Ocean, Ditch, Big oak. One to three words.
- `hazards`: replaces the red tags that the script chose. An empty list `[]` removes them.
- `leave`: the distance to leave for the last shot of a par 5. `"go_for_it"`: `true` or `false` decides whether the second shot goes for the green. Without it the script decides.
- `putts`: without it the page says which way the green falls.
- `edges`: `[-13, 9]` replaces the distances to the front and back edge, for greens where they make no sense, such as a double green.

## Pages with your own words

```json
{
  "rules_title": "Six rules of Pebble",
  "rules_note": "If you only remember one page, remember this one.",
  "rules": [{"title": "Stay below the hole.", "text": "Almost every green tilts back to front."}],
  "rules_extra": {"title": "Photo stops", "text": "The 7th tee, looking down."},
  "brief": ["**Wet ground.** The ball will not roll much."],
  "bring": "Layers, two gloves, towel, extra balls.",
  "caddie": "Maria",
  "quick_changes": ["**10 mph in your face:** one more club."],
  "putting_tip": "**Find the ocean.** That side is usually low.",
  "putting_extra": {"title": "Rebuilt greens", "text": "6, 8, 11 and 15 changed after the survey."},
  "walk": "Out along the cove, around the point at 7, home by the sea.",
  "highlights": [7, 8, 18],
  "card_note": "Loser buys lunch",
  "memory": {"title": "Our day at Pebble", "lines": ["Best shot of the day"], "saw": ["a sea otter", "seals"]},
  "sources": ["**Strategy** follows the resort's hole notes and an interview with a longtime caddie."]
}
```

- `**two stars**` make words bold.
- `brief` replaces what the script says about the weather. Leave it out unless you know more than the forecast.
- `highlights` are holes with a red number on the map of the course.
- `sources` go on the page About the numbers. The credits for maps, photos and heights are added by the script.

## Cover

```json
{"cover": {"title": "Pebble Beach", "line": "Sam and Alex", "date_line": "March 14, 2027", "photo": "cover-photo.jpg", "credit": "Photo: Jane Doe, CC BY-SA 4.0, Wikimedia Commons", "logo": "logo.png", "wordmark": "letters.png", "hole": 7, "back": "Eighteen holes by the sea", "back_line": "Opened 1919. Par 72."}}
```

- `photo` fills the top of the cover. `yardage.py photo` sets it and `credit` for you. A photo the player gave you needs no credit.
- `logo` sits under the photo, `wordmark` replaces the typed name. Both are printed in one light colour, so any PNG or JPEG works.
- `hole` picks the hole on the cover when there is no photo. Without it the script takes one with a lot of water and sand.

## Another language

`strings` replaces the fixed words. The full list is `TEXT` in `scripts/ybook/pages.py`. Keep the parts in `{braces}`.

```json
{"strings": {"aim": "瞄准", "ok": "可以失误", "never": "千万别", "putts": "推杆", "how": "怎么用这本书"}}
```

Letters that the book fonts do not have come from a font of the computer. If the build says that it found none, set `"font": "path/to/font.ttf"`.
