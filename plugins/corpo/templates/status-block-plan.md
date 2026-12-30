# The status block of a plan

This file is the one place where the block's shape is written down. The block is the first thing under the title of
`PLAN-<topic>.md`. The plan's manager keeps it true; the director and the `corpo` command read it, so the markers, the
field names and their order stay exactly as they are. Copy what is inside the code block, without the fence.

```
<!-- status: kept by this plan's manager, read by /corpo:director -->
## Status
- **Plan:** <topic> - PROPOSED | APPROVED <date> | DONE <date>
- **Home:** `<branch>` (`<worktree folder>`)
- **Updated:** <YYYY-MM-DD HH:MM>
- **Now:** <the open step and its state: running | STOPPED at <gate> | waiting to start>
- **Running:** <an executor in `<worktree folder>` since <date>> | nobody
- **Waiting on the user:** 1. <decision, its options, the recommendation> 2. ... | nothing
- **Blocked by:** <another plan's step | data | a merge> | nothing
- **Needs:** <a resource only one session can use at a time> | nothing
- **Next:** <the step after this one, model and effort, where its prompt is> | nothing
- **Code:** `<path or glob>`, `<path or glob>` | nothing
- **Touches other plans:** <what another plan or area reads or changes too> | nothing
- **Done:** <the closed steps> (reports: `<reports folder>/<topic>/`) | nothing
<!-- /status -->
```

## Rules for the whole block
- `|` separates the alternatives of a field: write one of them. Every field is there, on one line, in this order.
  "nothing" and "nobody" are written out, because an empty field looks like a forgotten one.
- The block stays under 2,000 characters (`limits.status_block_chars`). It says where things stand; the plan below it
  says why.
- The block explains itself: the director reads nothing else of the file. A label from below it (`R4`, `G2.1`, "the
  second decision") is written out in a few words.
- It is rewritten in place, never extended with dated lines, whenever one of its lines stops being true.

## The fields that need care
- **Plan:** one state word, with the date (YYYY-MM-DD) for APPROVED and DONE.
- **Home:** the branch that holds the live copy of the plan, and the folder that has it checked out, relative to the
  project's main folder, such as `.claude/worktrees/search`. In a project without worktrees the folder is `.`.
- **Updated:** the real time of the change (ask the system for it).
- **Running:** names the folder in backticks. `corpo check` warns when two sessions share one.
- **Waiting on the user:** each decision can be answered from this line alone: the options, and which is recommended.
- **Needs:** for example a test device, a staging server, a quiet machine for a speed measurement, or the user at the
  keyboard. The director compares these lines between plans.
- **Next:** what comes after the step on the Now line, so not that step again; "nothing" when it is the last one.
- **Code:** the paths the plan changes, from the project's root, each in backticks. The director compares them with
  what the project's areas own.
- **Touches other plans:** name the other file (`PLAN-<topic>.md`, `AREA-<topic>.md`) and what is shared.
