# A filled-in example

What the files of the workflow look like after some weeks of use. They come from the project in which this way of working
grew: a program that plays a 2D combat game from the picture on the screen. Its user wants two things: that it plays better
(an **area**, which never ends), and a window that shows what it sees and decides (a **plan**, which ends).

| Look at | To see |
|---|---|
| [HANDOFF.md](HANDOFF.md) | the page that every session loads: priorities, one row for each plan and area, what comes next, what is open. Under 40 lines |
| [PLAN-dashboard.md](PLAN-dashboard.md) | a plan in the middle of its life. Read the status block first; it says all that the director knows. Then "Decisions in force", and compare the steps: step 1 is closed, step 2 stopped at a missed gate, steps 3 and 4 wait |
| [plans/dashboard/step-1.md](plans/dashboard/step-1.md) | the report of step 1, moved out of the plan word for word by `corpo file-step`; the plan keeps the numbers and one line that points here |
| [AREA-combat-movement.md](AREA-combat-movement.md) | an area: how "better" is measured, what is still to try, and what was tried and closed, with its numbers |
| [areas/combat-movement/round-7.md](areas/combat-movement/round-7.md) | one round of that area. The numbers it must reach were written down before anything was built, and one of them was missed |
| [director-report.md](director-report.md) | what `/corpo:director` answered with these files |

**The place to look closely** is step 2 of the plan. Its limits came from a prototype that had no real screen, so the real
window costs more than was allowed. The executor did not change the limit and did not quietly show fewer pictures. It wrote
down the numbers, the cause it believes in and three ways to go on, and stopped. The manager put the question on the block's
"Waiting on the user" line, and the director made it the first point of the user's list.

What came next in the real project: the user accepted the numbers as measured, and a later step drew the picture through the
graphics card. The dashboard then needed 14.3 % of one core, with the picture.

**What was changed for the example.** The numbers, the reasons and the quoted words are the real project's. Names are changed,
both files are cut to what teaches, the dates of step 2 are moved so that both files show the same day, and the third way
in step 2's question, with its estimate, was added.

**Folders:** `plans/` and `areas/` here stand for `docs/plans/` and `docs/areas/` in a project. There the plan would be on its own
branch, `dashboard`, and the other files on the shared branch, `dev`. The files that they name, such as `dash/board.py`, do not
come with the example.
