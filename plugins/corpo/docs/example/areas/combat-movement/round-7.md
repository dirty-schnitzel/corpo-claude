# AREA-combat-movement, round 7: fewer steps back, only as often as the user makes them

**Result:** KEPT 2026-12-29, a near miss by the user's exception: +1.0 % points (+-1.3) on new seeds, quick turns -0.9 a
minute (+-0.2).

## What is lost today
When an enemy is near, the program can shoot at once or first take a step back. It steps back more often than the user:
with the enemy closer than 100 pixels in 25 % of the cases, the user in 18 %; at 100 to 150 pixels in 14 %, the user in
6 % (recordings of real runs). A needless step costs about half a second and two turns.

**The first idea was wrong, and only a measurement was spent on it, not a round.** It was: make the habit depend on the
distance, because one number, 0.285, stands for every distance. A helper let the program's own code look at 945 moments
of the user's recordings in which a step was possible; the user made 51. The distance explains nothing (slope -0.31 per
100 pixels, error 0.64). Nothing was built for it.

**What is wrong is the number itself.** Fitted again on recordings 1 and 3 (291 choices, 21 steps) it is **0.040 [0.023,
0.071]**. Checked on the five recordings that were not used for the fit: the user made 30 steps; 0.040 expects 31, 0.285
expects 120. Script: `tools/refine/step_habit.py`.

## The change and the bar
Written 2026-12-29 07:10, before anything was built.
- **The fault:** `step_habit` in `combat/steps.py` is 0.285. It was fitted three days earlier, when being hit was
  judged cheaper than today, and nobody fitted it again.
- **The change, one:** 0.285 becomes 0.040. Nothing else: not how long a step is, not how it ends.
- **The switch:** `steps.refit`, off by default.
- **It should bring:** steps back with a shot on offer down to about a quarter; quick turns down by 0.5 to 1.5 a minute;
  points open, -1 to +2 %. Fewer walks to and fro, but round 2 earns its gain on just these steps, so a part of it may
  go.
- **What speaks against it:** a step back protects a little (3 to 10 points fewer hits in 100 within the next 2.6
  seconds), so hits per kill may rise.
- **What the sample can show:** 40 pairs show 1.4 %. The expected gain may be smaller than that: the round can miss its
  bar although the change is good. That is accepted beforehand.

| Row | What is measured, on which data, with which command | Bar | Result |
|---|---|---|---|
| 1 | points on map A, seeds 1-40: `runs.py pairs best step-refit --map A --seeds 1-40` | higher beyond chance | 59,802 -> 60,834, **+1.7 % (+-1.4)**, higher in 26 of 40: MET |
| 2 | points on map B, seeds 1-40 | not more than 2 % lower | -0.8 % (+-1.7): MET |
| 3 | hits taken per kill, map A | not higher beyond chance | +1.0 % (+-5.3) in row 1; +0.6 % (+-3.5) with row 4: MET |
| 4 | the deciding test: points on map A, seeds 641-680, never used, read once | higher beyond chance | **+1.0 % (+-1.3)**, higher in 24 of 40: **MISSED** |
| - | reported, no bar: quick turns a minute on map A, all 80 pairs | | 6.7 -> 5.7, -0.9 (+-0.2); the user 3.7-4.5 |

**Kept when** rows 1 to 4 are met. **Put to the user when** row 4 just misses and the program is nearer to the user's play
in the steps and the turns; **not kept** when row 3 is missed, whatever the points say.

## For the builder
Branch `combat-movement-r7`, folder `.claude/worktrees/combat-movement-r7`, from the shared branch with rounds 1, 2 and 5.
The number stands in `combat/steps.py`; the fit is `tools/refine/step_habit.py`, do not run it again. Keep the price of
a hit that the number was fitted with beside it, so that the next change of that price is noticed.

## Built
Two commits on the branch. The switch chooses between the two numbers. Beside 0.040 stands the price of a hit that it was
fitted with, and a test fails when the settings hold another price: that is how the old number went stale. With the switch
off a whole run is the same as before to the last event, on both maps.
- Two trial pairs a map, before the test, no judgement: steps with a shot on offer 80 -> 15, steps without one 168 ->
  180.
- **Found:** two thirds of the program's steps back are made with no shot on offer, mostly because nothing else is
  possible. The habit does not touch those, so all steps together fall by about a fifth only, and the quick turns by
  less than hoped.
- **Found, not fixed:** two other numbers in `combat/aim.py` were fitted at an old price of a hit as well.

## Review
An independent agent got the branch, the section "The change and the bar", the tables and the commands, and no opinion.
- **What it confirmed:** the switch is off by default and changes nothing then; the steps now go with the distance as
  the user's do, without a rule for it:

  | Steps back after a shot, by the nearest enemy's distance in pixels | 0-30 | 30-60 | 60-100 | 100-150 |
  |---|---|---|---|---|
  | the user | 12.2 % | 11.1 % | 4.9 % | 3.3 % |
  | the program before | 15.8 % | 10.6 % | 9.1 % | 5.1 % |
  | the program now | 12.6 % | 8.8 % | 5.8 % | 3.7 % |

- **What it corrected:** the changed price of a hit explains only a quarter of the difference between the two numbers.
  The rest is that the user plays differently now: four older recordings, which the log had not mentioned, still give
  0.286. The number is the user's play of today; the true one lies between 0.03 and 0.10.
- **What speaks against it:** after a shot beside an enemy the program is hit within 2.5 seconds in 20.1 % of the cases
  instead of 18.9 % (+1.1 points, +-1.0). Weak, and it does not show in the hits per kill.
- **Seen on the way, not this change's:** one run on map B (seed 3) walks to and fro on one floor for 94 seconds. None of
  the other 239 runs there has more than 31. Its cause was found later and repaired.
- **Its advice:** keep it, for how it plays and not for the points, and correct the text.

## Verdict
By the bar it is not kept: row 4 is missed. It was written down beforehand that a near miss which brings the program
nearer to the user's play is put to the user. The manager recommended keeping it: both sets together give +1.3 % points
(+-1.0), the hits are the same, and the quick turns that round 2 had added are gone again.

**The user, 2026-12-29: "Yes to both"** (this round, and round 2, whose quick turns had waited for an answer). The switch
was turned on in a commit of its own, the tests were green, and the branch was merged.

**What it taught:** a number that was fitted once goes stale when something it rests on changes; it now carries the
value it was fitted with. And a first look at the data can end an idea before anything is built: here it replaced the
idea by a better one.
