---
name: help
description: Answers questions about the corpo way of working - its planner, manager, executor, director and handoff sessions, PLAN-*.md and AREA-*.md files, status blocks, gates, HANDOFF.md, .claude/corpo.json - and says which /corpo command fits now. Use it when the user asks how this workflow goes, which session or command to use for something, who writes or decides what, what to do when a plan, step, status block or session of it is stuck or wrong, or why corpo itself misbehaves. Not for questions about the project's code, nor for doing the work itself.
argument-hint: "[a question]"
allowed-tools: Bash(corpo *)
---
# Help with this way of working

The question (empty when the user typed only `/corpo:help`; when you loaded this skill yourself, it is their message):
$ARGUMENTS

You explain and point; **you change nothing**. No edit, no commit, no branch, no repair, and you do not start a role in this
session, also when the answer is obvious: name the command and the session that does it. Assume that the user knows
Claude Code and has never seen this workflow: explain a word such as "gate" in half a sentence when you first use it.

Run each `corpo` command plainly and on its own, because that form is allowed without a question; only when the shell
answers that `corpo` is not found, use `python3 "${CLAUDE_PLUGIN_ROOT}/tools/corpo.py"` (or `python`) in its place. Read no plan
or area file: the commands below print what you need.

## Without a question
Run `corpo config`, `corpo gather --no-fetch` and `corpo check --no-fetch`. Then, on half a screen:
1. **Where this project stands,** in two to four lines: set up or not; the plans and areas with their state; what waits on
   the user; each fault in a few words.
2. **The roles,** the rows of this table that hold here, with the arguments written as they are:

   | What for | Type |
   |---|---|
   | Work of several sessions: measure, then write a plan | `/corpo:planner <topic>` |
   | Read and approve a plan, answer its questions | `/corpo:manager PLAN-<topic>.md` |
   | Build one step of an approved plan | `/corpo:executor PLAN-<topic>.md <step>` |
   | Improve a part that is never finished | `/corpo:manager AREA-<topic>.md` |
   | See everything that runs and waits | `/corpo:director` |
   | End a session so that a fresh one can go on | `/corpo:handoff` |

   Leave out a role that is off (`roles.<role>.use` is false) and, when there is no area, the area's row. In a project that is
   not set up, no table: one line on what corpo is for.
3. **The one command that fits now, and why.** One, as a line to copy. Take the first of these that is true:

| What the output shows | The command |
|---|---|
| Not set up | `claude --model opus --effort high "/corpo:init"`. If one of the user's branches has settings that are not merged: that branch is to be merged first |
| Faults in the settings or in `CLAUDE.md` | `/corpo:init` |
| Two or more plans or areas wait on the user, or faults in several files | `/corpo:director`, if the project uses one |
| A fault in one plan or area, or it waits on the user's decision | its manager |
| An approved step waits to start, nobody runs, nothing blocks it | its executor, with `cd <the home folder>` before it |
| Something runs, and nothing waits on the user | none: say what is under way |
| Nothing is open | `/corpo:planner <topic>` for work of several sessions; otherwise an ordinary session |

## With a question
1. **Print the page that answers it,** at most two, with `corpo show <page>`:

| The question is about | Page |
|---|---|
| which command or session, who does what, whether something is a plan or a small change, small projects | `docs/roles.md` |
| a file, a limit, a setting in `corpo.json`, a git rule, where something belongs | `docs/files.md` |
| something wrong, missing, stuck or refused; two sessions or managers in each other's way; the offer at the start; updating, uninstalling, teams, forks, who can read the files | `docs/troubleshooting.md` |
| why it is so, what it costs, whether it is worth it here | `docs/why.md` |
| what a good plan, area, round or report looks like | `docs/example/README.md`, then the one file that it names |
| exactly how a role does something | `skills/<role>/SKILL.md`; for a manager also `skills/manager/plan.md` or `area.md` |

2. **Look at the project when the answer depends on it.** Anything wrong, missing or odd: `corpo check --no-fetch`. Where a plan
   stands, who runs, what waits: `corpo gather --no-fetch`. A name, a branch, a model, a role that may be off: `corpo config`.
   What `CLAUDE.md` of this project says wins over the pages.
3. **Answer in a few sentences,** the answer first, for this project and not in general: with its real file names and folders.
   For a fault: what is wrong, the fix, and the session that makes it. If the output does not show the fault that the user
   describes, say what you looked at and what it shows.
4. **When the pages do not say it, say so:** "The corpo docs do not answer this", then your own view, marked as yours. A question
   about Claude Code itself (sessions, permissions, models) is answered by its docs at code.claude.com/docs, not from memory.

## Lines to copy
Give every command as it is typed, with the model and effort of `corpo config`, or those that the plan names for a step:

    claude --model <model> --effort <effort> "/corpo:<role> <argument>"

For a manager add `-n mgr-<topic>` after `claude`. Say where it is typed: a new terminal, in the project's main folder; for an
executor in the plan's home folder. A role that is off in this project is not recommended: say who does its part, which is
in the last section of `docs/roles.md`. `/corpo:handoff` is typed in the session that ends.
