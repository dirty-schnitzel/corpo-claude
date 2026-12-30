# AREA-combat-movement: a game-playing program that fights and moves better

<!-- status: kept by this area's manager, read by /corpo:director -->
## Status
- **Area:** combat-movement - QUIET
- **Home:** `dev` (`.`)
- **Updated:** 2026-12-30 09:20
- **Owns:** `combat/**`, `movement/**`, `tools/refine/**`
- **Now:** no round open
- **Running:** nobody
- **Waiting on the user:** 1. When it suits you: 15 minutes of your own play recorded with the new weapon. (a) record them, (b) go on with the estimate that the program reaches about 93 % of your points. Recommended: (a); it holds nothing up
- **Blocked by:** nothing
- **Needs:** nothing now; a round's test needs about 20 minutes of this computer with nothing else computing
- **Next:** nothing until the user brings something. If they say "find the next": fewer quick turns, the first open idea
- **Touches plans:** `PLAN-dashboard.md`: its step 1 added fields to `combat/decision_log.py`, which cost about 0.05 of the 0.6 milliseconds that a decision may take
- **Last round:** 7, fewer steps back, only as often as the user makes them: +1.0 % points (+-1.3), a near miss, KEPT by the user, 2026-12-29 (log: `docs/areas/combat-movement/`)
<!-- /status -->

## What it is
A program plays a 2D combat game from the picture on the screen: it sees enemies on floors connected by ropes, decides
where to go, turns, shoots, and steps back from an enemy that comes too close. This area is how well it does that: small
changes, one at a time, each proven in a simulator of the game, then watched by the user in the real one. It is never
finished, because there is always a next small thing. The user, 2026-12-29: "good work, let's transition you into a
permanent area of the project for future refinement".

**It is quiet since 2026-12-30:** "movement and combat have been refined to a good state via the movement plan and are
now lower priority until something comes up" (the user). A round starts when the user brings something.

It owns `combat/` (which enemy, which shot, when to step back), `movement/` (which floor next, ropes, jumps) and
`tools/refine/` (the measuring tools). Beside it, not ours: `simulator/` (the game's copy that the tests play in) and
`vision/` (reading the screen). A fault found there is written down for whoever works on them.

**Where it came from:** PLAN-movement.md, closed 2026-12-29. Its rounds 1 to 7 are the ones below.

## How "better" is judged
- **The measure:** points an hour in the simulator; more is better.
- **The command:** `python tools/refine/runs.py pairs <best> <new> --map A --seeds 1-40`. A **pair** is one run of 16.6
  minutes by each version from the same **seed** (the number that fixes the random events), so that luck falls on both
  sides. `+-` is the 95 % range of the mean difference.
- **The bar for keeping a change,** all three:
  1. points higher beyond chance on map A, first on seeds 1-40, then on 40 seeds that no round has used (the deciding
     test, read once);
  2. hits taken per kill not higher beyond chance;
  3. points on map B not more than 2 % lower. A change that helps on one map only is no improvement.
- **A repair** that is not expected to bring points gets a bar of its own, written down before it is built.
- **What a sample can show:** 40 pairs show a difference of about 1.4 %, 160 pairs one of 0.7 %. For an effect under 2 %
  the number of pairs is fixed beforehand.
- **How it looks counts too.** A **quick turn** is a turn within 0.6 seconds of the last one; it looks restless. The
  program makes 5.7 a minute (round 7, 80 runs on map A), the user 3.7 to 4.5 (two recordings). Every round reports it.
- **The best version now:** the shared branch, with rounds 1, 2, 5 and 7. Simulated 60,700 points an hour on map A and
  38,100 on map B, +6.8 % (+-1.1) on map A over the version before round 1. In the real game 60,200 an hour over 50
  minutes, 55,800 before round 1 (2026-12-29).
- **Against the user:** an estimate, about 93 %. Their recorded play with the old weapon makes 55,100 points an hour in
  the real game; the new weapon gives the simulated program 16.8 % more, which would put the user at about 64,000. They
  have not been recorded with the new weapon.

## Decisions in force
- **One change a round,** measured before it is built; the expected gain is written down first (the user, 2026-12-29).
- **A near miss that brings the program closer to the user's own play is put to the user;** they may keep it although a
  number of the bar is missed (the user, 2026-12-29, "Yes to both"; round 7).
- **Asked of the user only:** a merge, a change that looks worse to somebody who watches, a change that wins points and
  costs hits, a test in the real game (the user, 2026-12-29).
- **No map by name in the code.** A rule speaks of floors and distances, never of map A (the user, 2026-12-29).
- **The new weapon is what is tested with;** the old one only as a check at the end of several rounds (the user,
  2026-12-29).
- **One decision of the program takes 0.6 milliseconds at most** (the median over whole runs). It is at 0.593: a change
  that makes it think more needs something else made faster first (measured 2026-12-29).

## Tools
| What for | Command |
|---|---|
| Play one version, results into `runs/` | `python tools/refine/runs.py run <name> --map A --seeds 1-40 [--set <switch>=on]` |
| Compare two versions that were played | `python tools/refine/runs.py pairs <best> <new> --map A --seeds 1-40`; read its first line, which names runs that stopped |
| Count the turns by their cause, beside the user's | `python tools/refine/turns.py <name> --map A` |

The runs of the best version are stored as `best`, seeds 1-40 on both maps. Switches stand in `combat/settings.py`.
Used seeds, so not fresh any more: 1-720 and 2001-2280.

## Open ideas
| Idea | What is known | Expected gain |
|---|---|---|
| Fewer quick turns | the program 5.7 a minute, the user 3.7-4.5; all turns 23.4 against 17.6. Most have nothing to do with a step away: it turns for whichever enemy is nearest at that moment | none in points; it looks calmer. Its own bar, as for a repair |
| Get into fewer moments with an enemy too close to shoot at | the program gets into them three times as often as the user (3.1 against 0.8 a minute on map A) and out of them as fast. Twelve small changes before round 1 brought little | under 1 % |
| A step back made as a jump, turning in the air | the user does it in 23 of 62 steps back | none in points; for the looks |
| `route.walk_on_joined`: walk on over the seam between two joined floors | built, off, never tested. It would act in 128 of 1,465 ways on map A | unknown; needs its round |
| `route.forget_old`: forget enemies that were lost and seen again under a new number | built, off, never tested. In a real run of 16 minutes the memory grew from 5 to 69 enemies | unknown; needs its round, since the choice of the floor rests on that memory |
| Fit two more numbers again: `PATIENCE` and `SPREAD` in `combat/aim.py`, which weigh one shot against another | found by round 7: they were fitted when being hit was judged cheaper, and the step-back number had gone stale in the same way. How much they are off is not measured: do that first | unknown |
| A jump planned for just before a landing | on slopes 7 in 4,465 jumps come too early and are lost | about 0.1 %; a repair |

## Closed ideas
| Idea | Result, with its numbers | Closed | Log |
|---|---|---|---|
| One list always: floors out of view compete with those in view at every choice | -0.2 % points (+-1.4), 40 pairs on map A; hits per kill -5.5 % (+-4.7). Would return only if hits ever matter more than points | 2026-12-29 | round 3 |
| A floor in view with a single enemy does not hide a better one out of view | +0.06 % points (+-1.2), 40 pairs. Round 1 already took what the choice of the floor can give | 2026-12-29 | round 4 |
| A step back always leads to a shot | +0.3 % points (+-1.0), 80 pairs; quick turns +0.26 a minute (+-0.22) | 2026-12-29 | round 6 |
| The step-back habit depends on the enemy's distance | the user's play does not show it: over 945 choices the slope is -0.31 per 100 pixels with an error of 0.64 | 2026-12-29 | round 7, first form |
| Stay on a floor until it is empty | -3.1 % points (+-1.7), 40 pairs | 2026-12-29 | measured only |
| Leave a floor faster after the last shot | nothing left to win: 0.04 seconds a kill behind the user [-0.04, 0.10], six real runs | 2026-12-29 | measured only |
| Shoot the enemies of a floor in a better order | the program's order costs 0.065 seconds a kill against the best possible one, the user's 0.063 | 2026-12-29 | measured only |
| Hold the shot key down while the enemy lives | at most 0.15 % of the time to win | 2026-12-29 | measured only |
| Climb ropes faster | a trip takes the program 2.01 seconds, the user 2.07 | 2026-12-29 | measured only |

## Rounds
| Round | The change | Result | Verdict |
|---|---|---|---|
| 1 | An enemy on the floor just left does not hide the other floors | +3.2 % points (+-0.7), 160 new pairs | KEPT |
| 2 | The end of a step is known beforehand, so the next shot follows without a stop | +2.6 % (+-1.3), 40 new pairs; quick turns +0.95 a minute | KEPT, on the user's word because of the turns |
| 3 | One list always | -0.2 % (+-1.4) | thrown away |
| 4 | A single enemy in view hides nothing | +0.06 % (+-1.2) | thrown away |
| 5 | A repair: no shot before the turn has taken effect | shots to the wrong side 561 of 42,996 -> 0 of 42,848; points -0.4 % (+-1.7) on map A | KEPT |
| 6 | A step back leads to a shot | +0.3 % (+-1.0), 80 pairs | thrown away |
| 7 | Fewer steps back, only as often as the user makes them | +1.0 % (+-1.3), 40 new pairs; quick turns -0.9 a minute (+-0.2) | KEPT, a near miss: the user's exception |

Each round's log is `docs/areas/combat-movement/round-<N>.md`; a new round is number 8.

<!-- An example that comes with the corpo plugin. The numbers and the reasons are a real project's; the names are changed
and the rounds are renumbered. Only the log of round 7 comes with it. -->
