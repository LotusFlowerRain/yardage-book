# Writing the holes

A golfer reads this page for twenty seconds, on a tee, with people waiting. Everything here follows from that.

## Lengths

The page has a fixed size. These limits keep the build free of warnings.

| Field | Limit | Example |
|---|---|---|
| `title` | 2 to 7 words | Stop at the cliff. Then go for glory. |
| `note` | 170 characters | Blind, uphill tee shot. The fairway ends at a cliff, so no driver. Shot 2 flies the ocean: enough club, smooth swing. |
| `aim` | 50 for one line, 95 for two | Tee: left-center. Shot 2: left half of the green. |
| `ok` | 50 | Left. Plan B is a pitch from the fairway. |
| `never` | 50 | Short or right: it's gone. |
| `putts` | 60 | Steep back to front. Stay below the hole. |
| `warning` | 85 | Rebuilt 2022. Arrows show an older survey: trust the tilt, not the details. |

## Voice

- Talk to one person, like a caddie who likes them. Short words, no adjectives that only decorate.
- Say what to do before what to avoid. A player who reads "don't go right" sees only the right side. One `never` per hole is enough.
- No distances in the text when the page already shows them. If you use one, copy it from `facts`.
- Every title is different. Read all eighteen in a row: they should sound like a round, with easy holes, a hard stretch and a finish.
- Match the player. A beginner needs one safe line. A scratch player wants to know which side opens the green.

## Choosing the clubs

`facts` proposes a plan. It takes the longest club that lands on short grass, away from sand and water. It cannot see trees that hang over a corner, a fairway that tilts, or firm ground. Check these and set `shots` when you know better.

- **Off the tee, think of the whole pattern, not the perfect shot.** Drives of most players spread over 60 yards or more from left to right. If a club brings trouble into both sides of that pattern, take the next one.
- **Distance is worth a lot.** Leave the driver in the bag for a reason that is on the map: a cliff, a ditch, a narrow neck, a corner. Not out of habit.
- **Lay up to a place, not to a number.** Closer is usually better. A full wedge is better when the last part is narrow or guarded. `leave` sets the distance that the plan aims for.
- **Into greens, aim for the middle,** then move away from the worst side. Look at the green facts: which side has the bunkers, and which way do putts fall?
- **The good miss** is the side with the most green between the ball and the flag, and an uphill chip. On a green that falls toward the player that is short.
- **Slopes:** below 2 percent is calm, 2 to 4 is medium, more than 4 is steep. On a steep green the only advice that matters is to stay below the hole.
- **Par 5:** the plan goes for the green in two only when a club from the ground clearly gets there. `"go_for_it": false` keeps it at three shots, `true` tries anyway. With water or a deep bunker in front, three is right for most players.

## Playing conditions

The "plays like" number has the hill in it, nothing else. For the rest:

- **Altitude:** the ball flies about 1.2 percent farther per 1,000 feet. `facts` tells you when it matters. Then fill in `today` for each club, and say so in `clubs_note`.
- **Cold:** about 2 yards less per 10°F for a driver. Mention it, do not calculate it.
- **Wind:** the script knows the direction for every hole. Point out the two or three holes where it changes the plan.
- **Wet ground:** little roll, soft greens. **Firm ground:** land it short and let it run.

## The rules page

Five or six rules, each a title of two to six words and one or two sentences. Only rules that are true for this course: the slope of the greens, where the scoring holes are, where a bogey is fine, which wind to fear, what to do near water. A rule that fits every course in the world ("keep your head down") does not belong here.
