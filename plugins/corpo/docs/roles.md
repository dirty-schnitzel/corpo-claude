# The roles, and which command to type

corpo splits the work on a project over several Claude Code **sessions** (a session is one conversation with Claude, in one
terminal). Each session has one role. What one of them learns and another one needs is written into files of the project, so
that any session can be closed and a fresh one can go on.

## Words used here
- **Plan:** the file `PLAN-<topic>.md`, a piece of work that ends. It has **steps**, built one after the other.
- **Gate:** the table of numbers at a step that decides whether the step is done.
- **Area:** the file `AREA-<topic>.md`, a part of the project that never ends, such as "search quality". It is improved in
  **rounds**, one change each, which is kept or thrown away by its numbers.
- **Status block:** the first lines of a plan or an area: where it stands, who works on it, what waits for the user.
- **Shared branch:** the git branch where finished work of all plans meets, `dev` unless the project says otherwise. In a team
  it is a branch of your own, such as `<initials>/dev`.
- **Worktree:** a second folder of the same repository with another branch in it, so that two sessions do not disturb each
  other.

## Which command for what?
| The situation | Type |
|---|---|
| "I have an idea for something bigger than one session" | `/corpo:planner <topic>` |
| "A plan is written": read it, answer its questions, approve it | `/corpo:manager PLAN-<topic>.md` |
| "The plan is approved, start step 2" | `/corpo:executor PLAN-<topic>.md 2`, in the plan's folder; the manager gives you the whole line |
| "A step stopped at its gate" | answer in the manager's session; if it is closed, `/corpo:manager PLAN-<topic>.md` |
| "The executor's context is full and the step is not done" | let it write "Where the step stands" into the plan, then ask the manager for the next executor's start |
| "I lost the overview" or "what should I do next?" | `/corpo:director` |
| "This part is never finished, make it better" | `/corpo:manager AREA-<topic>.md`, which also opens a new area |
| A small change or a small bug, done within one session | no command: an ordinary session, on a side branch |
| "I stop here" or "this conversation is getting long" | `/corpo:handoff`; it ends with the folder and branch to go on in |
| The project is not set up, or its setup should change | `/corpo:init` |
| A question about any of this | `/corpo:help <question>` |

`/corpo:handoff` and `/corpo:help` work in any session. The others are the first message of a **new** session, because each
role starts with an empty conversation. The model is chosen when a session starts, so type the whole line in a terminal, for
example:

    claude --model opus --effort high "/corpo:director"

**Is it a plan, a round or neither?** One session is enough: neither. Several sessions, or nobody knows yet which way is
right: a plan. One small change to an area, whose effect can be measured: a round of that area.

## The five that carry the work
| Role | Started with | Model, effort | Reads | Writes | Ends when |
|---|---|---|---|---|---|
| **Planner** | `/corpo:planner <topic>` | opus, xhigh | your answers, the code, its own measurements | `PLAN-<topic>.md`, PROPOSED | the plan is written and committed |
| **Manager** | `/corpo:manager PLAN-<topic>.md` or `AREA-<topic>.md` | opus, high | the top of its file, the open step, git | its file: the status block, your decisions, the executors' starts; moves closed reports out | the plan is DONE; an area's manager is opened again when needed |
| **Executor** | `/corpo:executor PLAN-<topic>.md <step>` | opus, high; the plan may say otherwise | the block, the decisions in force, its own step | code and tests on the plan's branch; its report, in the plan | its step is done, or stopped with the numbers |
| **Director** | `/corpo:director` | opus, high | the status blocks of all plans and areas, git | the rows of plans and areas in `HANDOFF.md` | it has reported; start a fresh one next time |
| **Handoff** | `/corpo:handoff`, in any session | the session's own | what the session did | `HANDOFF.md` to the present state, finished work into the history file | the state is committed |

`corpo config` prints the models and efforts of your project. They stand in `.claude/corpo.json` (see `files.md`).

Two more are not roles. `/corpo:init` studies the project, proposes a setup and writes it after your yes. `/corpo:help`
answers questions and changes nothing.

**Helpers.** A session can hand one question to a helper with a small context of its own, and gets a short report back:
`corpo:opus-helper` for a measurement or an investigation, `corpo:sonnet-helper` for a plain lookup, `corpo:run-analyst` for the
raw logs of a run. You can ask for one by name: `@corpo:run-analyst why did the last test run stop?`

## What a role never does
- **Planner:** builds no product code, only scripts that measure. It starts no step.
- **Manager:** builds nothing and measures no gate. It does not decide for you, does not soften a gate, and does not touch
  the files of a running executor.
- **Executor:** builds nothing beyond its step, works around no missed gate, does not edit the status block or `HANDOFF.md`.
- **Director:** does not edit plans, areas or blocks, and answers no plan's question. If a block is wrong, it says so and names
  the manager.
- **All of them:** no commit to the main branch, no `git add -A`, no switching of another session's folder to another branch.
  You merge into the main branch. In a project that is not set up they ask before their first commit, and `/corpo:handoff`
  commits nothing.

## What is yours
You approve plans, decide what happens after a missed gate, bring what only you have (data, access, a look at the screen)
and merge. Each open question stands on the "Waiting on the user" line of a status block, with its options and a
recommendation, so you can answer "1b" in the manager's session.

## A small project uses less
Every role is one more session to open. `/corpo:init` proposes only what fits, and `"use": false` in `.claude/corpo.json`
switches a role off:
- **Handoff alone** is enough when the work is small and one session follows the other.
- **Planner, executor, handoff:** one larger piece of work, one session at a time, all in one folder (`"worktrees": false`).
- **Add managers** when plans have more than two or three steps, when two sessions work at once, or when there is an area.
- **Add the director** when two or more plans or areas run at once.

When a role is off, the others take over its part. Without managers, you approve the plan in the planner's session, and the
executor keeps the status block true. Without the director, the manager writes its own row in `HANDOFF.md`.
