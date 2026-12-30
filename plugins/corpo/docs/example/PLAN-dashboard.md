# PLAN-dashboard: a window beside the game that shows what the program sees and decides

<!-- status: kept by this plan's manager, read by /corpo:director -->
## Status
- **Plan:** dashboard - APPROVED 2026-12-16
- **Home:** `dashboard` (`.claude/worktrees/dashboard`)
- **Updated:** 2026-12-30 10:40
- **Now:** step 2, the board, is built and STOPPED at G2.2: with the picture shown it costs 22.5 % of one processor core (limit 15 %), and drawing the window takes 5.78 ms in the slowest 1 % of cases (limit 5 ms); its other rows are met
- **Running:** nobody
- **Waiting on the user:** 1. G2.2: (a) accept the numbers as measured, (b) one more session that draws the picture through the graphics card, (c) show 30 pictures a second instead of 57. Recommended: (a) now, with (b) as a step of its own after step 3
- **Blocked by:** nothing
- **Needs:** step 3: the user at the screen for about 5 minutes (G3.3)
- **Next:** step 3, the marks over the picture; Opus, high; its prompt is in the step's section
- **Code:** `dash/**`, `tools/dash/**`, `combat/decision_log.py`
- **Touches other plans:** AREA-combat-movement owns `combat/decision_log.py`, to which step 1 added fields: they cost about 0.05 of the 0.6 milliseconds that one decision may take. PLAN-live-map wants a place on the board of step 2
- **Done:** step 1 (reports: `docs/plans/dashboard/`)
<!-- /status -->

## Decisions in force
- **The dashboard is a program of its own.** It reads what the game-playing program publishes, and that program never
  waits for it (the user, 2026-12-14; M1).
- **The first version shows only what the program knows already:** nothing new is computed for a widget (a part of the
  board that shows one thing) (the user, 2026-12-15).
- **The larger decision log costs 0.04 to 0.06 milliseconds a decision,** inside the area's limit of 0.6. The user,
  2026-12-19: "I accept 0.5ms if it's the cost of running the dashboard" (`docs/plans/dashboard/step-1.md`).
- **Every run publishes its state; `--no-dash` runs without it.** A run that is compared with one from before 2026-12-19
  says which of the two it was (the user, 2026-12-19; step 1's report).

## The goal
The user, 2026-12-14: they watch every run, and today they see only the game and lines of text. When the plan is done, a
window beside the game shows what the program sees, which choices it had and which one it took, and has a button for
everything that needs a key today.

## Requirements
| # | What it must do | How good, how fast | Who said so |
|---|---|---|---|
| R1 | Show the choices of each decision and the one taken | equal to the run's record, always | the user, 2026-12-15 |
| R2 | Not disturb the program | no decision changes; under 0.10 ms at each look | the user, 2026-12-14; M1 |
| R3 | Look like the approved drawing | the user judges it | the user, 2026-12-16: "I approve the plan, subject to widget changes" |

**Not part of this plan:** a map of the whole level (PLAN-live-map), and any change to how the program reads the screen.

## Measured
### M1. What does it cost the program to publish its state?
At each **look** (the program reads the screen 30 times a second) it writes its state into memory that both programs
share. In a prototype, 30 seconds, 870 looks: **0.075 ms** in the middle (the median), 0.138 ms at p99 (99 of 100 looks
are faster), 0.273 ms at most; with the picture copied too 0.305 / 0.521 / 1.068 ms. No look came late. A dashboard that
hangs changes nothing. Script: `tools/dash/measure_publish.py`.

### M2. How does the user know that what they see is true?
A finished run can be played back into the same memory, picture and state at their real speed. So every step can be tested
without the game, against the run's own record. Script: `tools/dash/replay.py`.

### M3. What does it cost to draw the board?
In a prototype **without a real screen**: 10.5 % of one core with the picture at 58 a second, the window drawn in 0.46 ms
(median), 3.15 ms at p99. *Step 2 showed that this was the wrong way to measure it: the screen's own part is missing.*

## Ruled out
- **A more compact format for the state than text:** it saves 6 millionths of a second at best (13 against 7; M1's
  prototype).
- **Panels that can be dragged out of the window:** for the whole drag they are windows of their own and cover the game on
  97 of 113 steps of the drag.
- **A list of "why no shot":** "let's drop it from the plan and add it as p2 possiblity after initial release" (the user,
  2026-12-15).

## The design
1. **The channel** (`dash/channel.py`), the only code that both programs use: the state as text, once a look; the last
   1,024 lines of the log; the picture, copied only while somebody watches; the clicks, which the program answers.
2. **The decision log** (`combat/decision_log.py`) grows: every choice of a decision with its value, not only the one taken.
3. **The board** (`dash/board.py`, `dash/widgets.py`): one window without borders inside, nine widgets at fixed places.

## Steps
| Step | What exists when it is done | Blocked by | Run as |
|---|---|---|---|
| 1 | The program publishes its state, and a finished run can be played back into the same memory | nothing | Opus, high |
| 2 | The board with its nine widgets, on played-back runs | step 1 | Opus, high |
| 3 | The program's marks over the picture: enemies, target, own place | step 2 | Opus, high |
| 4 | Edit mode: the user moves, removes and adds widgets | step 2 | Opus, medium |

### Step 1: the channel
Build parts 1 and 2 of the design and the player for finished runs. Leave every decision of the program as it is.

**Gate**
| Row | What is measured, on what, with which command | Limit | Result |
|---|---|---|---|
| G1.1 | 60 seconds with 30 and 60 looks a second: `python tools/dash/gate_channel.py` | 0 states torn, repeated or lost | 0: MET |
| G1.2 | the decisions of nine recorded runs, before and after: `python tools/dash/same_decisions.py` | every file equal | equal: MET |
| G1.3 | the time to publish in a live run of 10 minutes, median / p99: `python tools/dash/gate_live.py cost` | 0.10 / 0.25 ms; with the picture 0.40 / 0.80 ms | 0.060 / 0.085 ms; 0.263 / 0.393 ms: MET |
| G1.4 | from a click to the program's answer, in a live run: `python tools/dash/gate_live.py clicks` | p99 60 ms, 30 clicks or more | 34.2 ms, 45 clicks: MET |
| G1.5 | a finished run played back: `python tools/dash/replay.py <run> --check` | every look once, in order | 17,890 of 17,890: MET at the third try |

#### Step 1: report
Filed 2026-12-20: moved word for word to `docs/plans/dashboard/step-1.md` (35 lines, sha256 0b4455d58075).

### Step 2: the board
Build part 3 of the design on played-back runs. The approved drawing is `docs/plans/dashboard/board.png`; nothing moves yet.

**Gate**
| Row | What is measured, on what, with which command | Limit | Result |
|---|---|---|---|
| G2.1 | what the widgets show, against the record of the run of G1.3: `python tools/dash/gate_board.py same` | 0 looks different | 0 of 17,647: MET |
| G2.2 | the cost on the real screen, 10 minutes each: `python tools/dash/gate_board.py cost [--picture]` | one core: 10 % without the picture, 15 % with it; drawing the window p99 5 ms | 5.9 %, 5.24 ms; 22.5 %, 5.78 ms: **MISSED** |
| G2.3 | the user compares the screen with the approved drawing | "it matches" | "MATCHED": MET |

**Prompt.** Read M2 and M3, then "The design", part 3, and look at the drawing. First action: play the run of G1.3 back
(`python tools/dash/replay.py runs/dash_g1`) and print one widget's data. Since the plan was written the user has decided
that a click may take the keyboard away from the game for a moment, so nothing is built against it.
**Goal line:** none, G2.3 needs the user.

#### Step 2: report
**Stopped at G2.2, with everything built.** Branch `dashboard`; the tests of the dashboard: 144 passed.

**What was built:** `dash/view.py` turns a state into what each widget shows, as data, so that the gate compares data and not
pictures; `dash/widgets.py` draws the nine widgets; `dash/board.py` is the window.

**The gate**
- **G2.1 MET** (`gate_board.py same`): 17,647 of 17,647 looks equal to the run's record, 220 of 220 log lines, 480 of 480
  keys. A first check of 200 random looks held only one with a shot in it, so the whole run was compared.
- **G2.2 MISSED on three of four numbers** (`gate_board.py cost`, the real screen, 10 minutes each):

  | | One core, limit | measured | Drawing the window, p99, limit | measured |
  |---|---|---|---|---|
  | without the picture | 10 % | 5.9 % | 5 ms | **5.24 ms** |
  | with the picture, 57 a second | 15 % | **22.5 %** | 5 ms | **5.78 ms** |

  *The cause, and I am fairly sure of it:* the limits come from M3, which had no real screen. Our own work is about 0.4 ms a
  picture, measured without a screen; bringing the window to the real screen takes about 2.9 ms more, and M3 could not see
  that. I did not lower the number of pictures to get under the limit, because that changes what was agreed.
- **G2.3 MET:** the user, with the screen beside the drawing: "MATCHED".

**Found and not fixed:** two recordings made within one minute and of the same length get the same name, and the second one is
not stored. That is `tools/record.py`, not this plan's.

**Questions for the user**
1. G2.2. The program itself is not slower for it: this is the cost of the dashboard, on another core.
   (a) Accept the numbers as measured. (b) One more session: the picture is drawn through the graphics card. I expect the
   cost to fall well below 15 %, but have not measured it. (c) 30 pictures a second instead of 57: by the numbers above
   about 14.6 %, and the picture looks less smooth. Recommended: (a) now, and (b) as a step of its own after step 3,
   because step 3 draws on the same picture and shows what it really costs.

### Step 3: the marks over the picture
The program's own view as marks on the picture: every enemy it holds, its target, its own place. One button switches them,
off at the start.

**Gate**
| Row | What is measured, on what, with which command | Limit | Result |
|---|---|---|---|
| G3.1 | the marks drawn against the record, 200 looks of a played-back run: `python tools/dash/gate_marks.py same` | 0 different | |
| G3.2 | what the marks add to publishing, in a live run: `python tools/dash/gate_live.py cost` | p99 0.10 ms | |
| G3.3 | the user watches a live run of 5 minutes: do the marks sit on the enemies? | "yes" | |

**Prompt.** Read the block, step 2's report and "The design", part 1. The marks are drawn on the newest picture, also when
they are a look older: the picture never waits for them. The user's answer to G2.2 stands in "Decisions in force"; if it is
not there, stop: the step is not free yet.
**Goal line:** none, G3.3 needs the user.

### Step 4: edit mode
A button unlocks the board: widgets can be moved, removed and added from a list, and the places are kept.

**Gate**
| Row | What is measured, on what, with which command | Limit | Result |
|---|---|---|---|
| G4.1 | a test drags every widget to 20 places: `python -m unittest tests.test_dash_edit` | never over the game, never a second window | |
| G4.2 | the places after a restart, same test | all equal | |

**Prompt.** Read "Ruled out", second line, before you choose how to drag. First action: write G4.1's test and see it fail.
**Goal line:** `/goal every row of step 4's gate has its result written in PLAN-dashboard.md, or step 4 is written there as STOPPED with the numbers of the missed row`

## Stop rules
An executor stops, writes down what it saw and asks when:
1. A gate row is missed. No workaround, no softer limit, no other measurement that happens to pass.
2. The step needs a change outside the block's Code line, or in what another plan or area works on.
3. Something under "Measured" or a decision in force turns out to be wrong.
4. A decision of the program changes because of the dashboard (G1.2's command shows it).
5. Publishing costs more than its limit. No second process and no thread is added to the program as a way around.
