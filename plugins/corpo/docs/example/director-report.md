# What `/corpo:director` answered

A real answer, word for word: the command was typed in a project that held the files of this folder and a second plan,
PLAN-live-map, which is not here. Before it, the dashboard's row in HANDOFF.md still said "step 2 running", and the live
map had no row; the HANDOFF.md beside this file is the one that the director left.

---

State at 17:18. **Dashboard step 2, the board, is built but stopped at its gate G2.2: showing the picture costs more processor time than the limits allow.** The live map also waits for you: its plan is not approved yet.

| Plan | State | Now | Needs from you |
|---|---|---|---|
| **Dashboard** | 🟠 **Waiting for you** | Step 2 uses 22.5 % of one processor core (limit 15 %), and drawing the window takes 5.78 ms in the slowest 1 % of cases (limit 5 ms). Everything else at the gate is met. Nobody is running | **Decide:** (a) accept the numbers, (b) spend one more session on drawing through the graphics card, or (c) show 30 pictures a second instead of 57. The plan recommends (a) now, with (b) as its own step after step 3 |
| **Live map** | 🟠 **Waiting for you** | Proposed: one step, the drawing, about one session. Nothing starts before your approval | **Approve** the plan, and **decide** where the map goes: (a) a widget on the dashboard's board, or (b) its own window. The plan recommends (a) |

| Area | State | Now | Needs from you |
|---|---|---|---|
| **Combat and movement** | ⚪ **Quiet** | No round open. You kept round 7, fewer steps back, on 2026-12-29: +1.0 % points (±1.3), a near miss | When it suits you: **record** 15 minutes of your own play with the new weapon. The alternative is to keep the estimate that the program reaches about 93 % of your points. It holds nothing up |

**Dashboard, G2.2:** (a) leaves both numbers over their limits until the later graphics-card step. (b) puts one session before step 3. The block does not say what (c) would measure.

**To note:**
- **The chain starts at G2.2.** The map's drawing can start once you approve it, but its place on the board waits until dashboard step 2 is closed.
- **Shared file, live map and dashboard:** with the widget option, the live map changes `dash/widgets.py`, which is inside the dashboard's code. Both blocks name the overlap, but not who goes first. I advise closing step 2 and merging `dashboard` into `dev` before the widget is added.
- **Shared file, dashboard and combat:** dashboard step 1 changed `combat/decision_log.py`, which the combat area owns. Both blocks say so, at a cost of about 0.05 of the 0.6 ms allowed per decision.
- **Your time at the screen:** dashboard step 3 needs you for about 5 minutes, and the recording needs 15. There is one game and one screen, so do them one after the other.
- **Order:** I would put the dashboard first, as your priorities in HANDOFF.md do.

**Your list:**
1. **Answer G2.2,** in the dashboard manager's session. With (a), step 2 can close, `dashboard` can be merged into `dev`, and step 3, the marks over the picture, comes next.
2. **Approve the live map and choose its place,** in that plan's manager session. This lets the drawing start.
3. **Record the 15 minutes of play** when it suits you.

`corpo check` found no faults, and no worktree had uncommitted files.

HANDOFF.md: I updated the dashboard row and added the live map row, commit `66e9e0b` on `dev`. There is no remote, so nothing was pushed.
