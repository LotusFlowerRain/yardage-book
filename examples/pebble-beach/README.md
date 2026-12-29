# Pebble Beach

The [book on the front page](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/pebble-beach-example.pdf), made for two golfers who do not exist. To build it yourself:

```
cd skills/yardage-book
python -m pip install numpy pillow reportlab pypdfium2
python scripts/yardage.py fetch relation/3741806 ../../work/pebble
cp ../../examples/pebble-beach/book.json ../../work/pebble/
python scripts/yardage.py photo ../../work/pebble "File:Pebble Beach Golf Club, Pebble Beach, California LCCN2011634721.tif"
python scripts/yardage.py build ../../work/pebble
```

The cover photo is by Carol M. Highsmith, in the public domain. Change the date in `book.json` to get the forecast for another day.
