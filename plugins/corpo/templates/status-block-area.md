# The status block of an area

This file is the one place where the block's shape is written down. The block is the first thing under the title of
`AREA-<topic>.md`. The area's manager keeps it true; the director and the `corpo` command read it, so the markers, the
field names and their order stay exactly as they are. Copy what is inside the code block, without the fence.

```
<!-- status: kept by this area's manager, read by /corpo:director -->
## Status
- **Area:** <topic> - ACTIVE | QUIET | RETIRED <date>
- **Home:** `<shared branch>` (`.`)
- **Updated:** <YYYY-MM-DD HH:MM>
- **Owns:** `<path or glob>`, `<path or glob>`
- **Now:** <round N: the change, and its stage> | no round open
- **Running:** <an executor or agent in `<worktree folder>` since <date>> | nobody
- **Waiting on the user:** 1. <decision, its options, the recommendation> 2. ... | nothing
- **Blocked by:** <a plan's step | data | a merge> | nothing
- **Needs:** <a resource only one session can use at a time> | nothing
- **Next:** <what is done when this round is closed, or what would start the next one> | nothing
- **Touches plans:** <`PLAN-<topic>.md`: which of the area's files it changes> | nothing
- **Last round:** <number, the change, its result with the number, date> (log: `<area logs folder>/<topic>/`) | none yet
<!-- /status -->
```

## Rules for the whole block
- `|` separates the alternatives of a field: write one of them. Every field is there, on one line, in this order.
  "nothing" and "nobody" are written out, because an empty field looks like a forgotten one.
- The block stays under 2,000 characters (`limits.status_block_chars`). It says where things stand; the file below it
  says why.
- The block explains itself: the director reads nothing else of the file. A label from below it (`row 3`, "the second
  decision") is written out in a few words.
- It is rewritten in place, never extended with dated lines, whenever one of its lines stops being true.

## The fields that need care
- **Area:** one state word; RETIRED has its date (YYYY-MM-DD). ACTIVE: a round is open, or the next one is proposed
  without being asked. QUIET: no round is open, and one starts when the user brings something. An area is never DONE.
- **Home:** the branch that holds the live copy, normally the shared branch, and the folder that has it checked out,
  relative to the project's main folder; `.` is the main folder itself.
- **Updated:** the real time of the change (ask the system for it).
- **Owns:** paths from the project's root, each in backticks. `*` stays inside one folder, `**` crosses folders, a
  folder covers everything under it. The director compares them with what the plans change.
- **Now:** the stage is measuring, building, testing, in review, or waiting for the user's verdict. While a round is
  open its log is on its branch: name the branch.
- **Running:** names the folder in backticks. `corpo check` warns when two sessions share one.
- **Waiting on the user:** each decision can be answered from this line alone: the options, and which is recommended.
- **Touches plans:** the area's side of an overlap; the plan's block has a line for its own side.
