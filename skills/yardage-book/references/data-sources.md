# Where the data comes from

No keys, no accounts. Every source is free and public.

| What | Where from | Covers | Licence |
|---|---|---|---|
| Holes, greens, bunkers, tees, water | OpenStreetMap (Overpass, Nominatim) | the world, as far as volunteers drew it | ODbL, credit needed |
| Aerial photo, about half a metre | USGS and USDA (NAIP) | USA | public domain |
| Heights, one metre laser survey | USGS 3D Elevation Program | most of the USA | public domain |
| Heights, coarse | Terrain tiles on AWS | the world | open, see the credits page |
| Cover photo | Wikimedia Commons | famous courses, as far as people uploaded photos | differs by photo, credit needed |
| Forecast | Open-Meteo | the world, 15 days ahead | CC BY 4.0, free for private use |

The credits page of the book names them. Keep it.

## The web is blocked

Some assistants run code without web access, or only with package downloads. The scripts need these hosts:

```
overpass-api.de
overpass.private.coffee
overpass.kumi.systems
nominatim.openstreetmap.org
imagery.nationalmap.gov
basemap.nationalmap.gov
elevation.nationalmap.gov
s3.amazonaws.com
api.open-meteo.com
commons.wikimedia.org
upload.wikimedia.org
pypi.org
files.pythonhosted.org
```

Tell the person which hosts to allow and where: in Claude under Settings, Capabilities, at code execution, where network access can be widened (the names may change). If they cannot, offer to run it with an agent on their own computer, such as Claude Code or Codex. Do not build a book from remembered distances instead.

## The course is not found

- Use the local spelling, fewer words, or the name before a sponsor took over.
- `find --near LAT,LON --km 3` lists everything around a place.
- Several courses at one place: `fetch` names them all. Choose with `--course "South"`.
- Nines that combine: OpenStreetMap often has them as separate courses. Fetch the one with the most holes, and add the others with a patch.

## A hole is missing or wrong

Write the holes in a patch file, with positions as `[latitude, longitude]` from any map, tee first, then corners, then the middle of the green:

```json
{"holes": {
  "7": {"line": [[36.55935, -121.93268], [36.55846, -121.93269]],
        "green": [[36.5586, -121.9328], [36.5586, -121.9326], [36.5583, -121.9326], [36.5583, -121.9328]]}
}}
```

`green` is optional. Without it the script takes the green of the map at the end of the line, or draws a circle when there is none. A patch also moves a hole whose line on the map is wrong, for example when the tees changed. Then:

```
python scripts/yardage.py fetch way/123 folder --patch patch.json
```

Read positions off a map service with your eyes or ask the player. Do not copy a commercial map. If the person has an OpenStreetMap account, suggest that they add the hole there, so that the next golfer has it.

Running `fetch` again keeps `book.json`.

## The photo or the heights did not load

The USGS servers have slow hours. `fetch` tries several times and then says what is missing in a line that starts with NOTE. Run it again later. A book with drawn maps is fine in the meantime.

## How exact is it?

- Shapes on the map are usually within 3 yards. The scorecard length decides where the tee stands, so the distances fit the card.
- Hills are good to about a yard with the laser survey, and to about 5 yards with the coarse heights.
- Green slopes show the tilt of a green and its big ridges. A one metre survey does not show the last small break. Greens that were rebuilt after the survey are wrong, which is why the year is on the credits page.
- Flags move every day. The book shows the front and back edge for this reason.
