# Handoff: where the game-playing program stands

## The goal and the priorities
- The program plays on its own, and the user can see at any moment why it does what it does.
- When two things compete, the dashboard comes first: movement and combat "are now lower priority until something comes up"
  (the user, 2026-12-30).

## Running plans
| Plan | Home | State and step | Waits on the user | Block of |
|---|---|---|---|---|
| `PLAN-dashboard.md` | `dashboard` | APPROVED; step 1 closed, step 2 (the board) built, stopped at G2.2 | G2.2: accept the drawing cost, one more session, or 30 pictures a second | 2026-12-30 10:40 |
| `PLAN-live-map.md` | `live-map` | PROPOSED; step 1 (the drawing) not started | approve the plan; the map as a widget on the board or in its own window | 2026-12-29 21:30 |

## Areas
| Area | State | Now | Waits on the user | Block of |
|---|---|---|---|---|
| `AREA-combat-movement.md` | QUIET | no round open; round 7 kept 2026-12-29 | when it suits: 15 minutes of their own play with the new weapon | 2026-12-30 09:20 |

## The order after the running plans
1. A long live run, which the user watches and judges, with the dashboard open. An ordinary session, Opus, medium.

## Decisions that span plans
- One live run at a time: there is one game and one screen (the user).
- Nobody measures a speed while another session computes on this machine (the user).

## Open items that belong to no plan
- Two recordings made within one minute and of the same length get the same name, and the second one is not stored
  (`tools/record.py`; found by step 2 of PLAN-dashboard). To decide: repair it, or live with it.

## Branches
- `dashboard`: PLAN-dashboard's home, steps 1 and 2. It is merged into `dev` when the user has decided G2.2.
