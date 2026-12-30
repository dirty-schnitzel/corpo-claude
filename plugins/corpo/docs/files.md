# The files, the settings and the git rules

One rule explains where everything goes: **content is filed by how long it stays true.** A rule that always holds is loaded
into every session; the state of this week stands in a short page that is rewritten; finished work goes to where it is only
searched. When one file holds all three, it grows until nobody can read it.

## The files
| File | What it holds | Who writes it | Who reads it | Branch | Limit |
|---|---|---|---|---|---|
| `CLAUDE.md` | what is always true: how to build, how to work; one section of it is corpo's | you; `/corpo:init` its own section | every session, by itself | every branch | 200 lines |
| `.claude/rules/<part>.md` | what is always true for one part of the code | you, on your word a session | a session that touches a file named under `paths:` | every branch | short |
| `HANDOFF.md` | what is true now and what comes next | the director (rows of plans and areas), `/corpo:handoff` (the rest) | every session: `CLAUDE.md` loads it by the line `@HANDOFF.md` | shared | 150 lines, 15,000 characters; a row 300 |
| `PLAN-<topic>.md` | a piece of work that ends: goal, measurements, design, steps with gates, open reports | the planner; then its manager; the executor its own report | its manager and executors; the director its block only | its own, named on the block's Home line | the block 2,000 characters |
| `AREA-<topic>.md` | a part of the project that never ends: how "better" is judged, open and closed ideas, rounds | its manager | its manager; the director its block only | shared | the block 2,000 characters |
| `docs/plans/<topic>/step-<n>.md` | the report of a closed step, moved there word for word | the manager, with `corpo file-step` | who needs the details | the plan's | none |
| `docs/areas/<topic>/round-<n>.md` | the log of one round: the change, the numbers it must reach, the result | the area's manager; the builder its own part | the same | shared; while the round is built, the round's own | none |
| `docs/prompts/<topic>-plan.md` | the brief for a planner; deleted when the plan is written | you, `/corpo:init` or an area's manager | the planner | shared | none |
| `HISTORY.md` | finished work, word for word, the newest at the end | `/corpo:handoff`, the director | nobody whole; it is searched | shared | none |
| `.claude/corpo.json` | the settings | `/corpo:init`, or you | the `corpo` command, for all sessions | every branch | |
| `.claude/settings.json` | Claude Code's own settings; corpo has two permissions in it | `/corpo:init`, if you agree | Claude Code | every branch | |

If you keep one of the last two or `CLAUDE.md` out of git, `/corpo:init` never commits a file of that name, because a merge would
overwrite yours: its part goes into your own file (`CLAUDE.md`) or into `.claude/settings.local.json`.

A plan is copied into every branch made while it exists, so there are old copies. The one that counts is on the branch that
its **Home** line names; `corpo gather` finds it and says which copies are older.

The shapes of these files are the plugin's templates; `corpo show templates/PLAN.md` prints one of them. Filled-in ones are
in the folder `example/` beside this page.

### The status block
The first lines of a plan or an area, between `<!-- status ... -->` and `<!-- /status -->`: its state (a plan PROPOSED, APPROVED
or DONE; an area ACTIVE, QUIET or RETIRED), where its live copy is, what happens now, who runs, what waits on you, what blocks
it, what it needs, what comes next, which files it works on. Every field is there, on one line; "nothing" is written out. It
is rewritten in place when a line stops being true, never extended. `corpo show templates/status-block-plan.md` (or
`-area.md`) prints the exact shape. Programs read it, so the names of the fields stay as they are.

### The `corpo` command
A small program that comes with the plugin. It is on the path of the shell that Claude uses, not of your own terminal: ask in
a session, for example "run corpo check". `corpo gather` prints the state of every worktree, plan and area. `corpo check` names
known faults with their fixes (`troubleshooting.md` has them all). `corpo config` prints the settings. `corpo stats` prints how
much context this project's sessions use, as totals. `corpo survey`, `corpo show`, `corpo file-step` and `corpo hook` are used by
the skills. Only `file-step` writes into the project: it moves a report from a plan into a file.

## `.claude/corpo.json`
Every key may be left out; then the default holds. `corpo config` prints what holds, and names faults.
| Key | Default | What it is |
|---|---|---|
| `version` | `1` | the version of this file's format |
| `shared_branch` | `"dev"` | the branch where finished work of all plans meets, and where `HANDOFF.md` lives |
| `main_branch` | `"main"` | the branch that only you merge into; in a team the team's branch |
| `remote` | `"origin"` | the name of the git remote. Without a remote nothing is pushed or fetched |
| `push` | `true` | `false`: sessions commit and never push, for example because others can read the remote. They still fetch; pushing is then yours |
| `worktrees` | `true` | each plan gets a folder of its own under `.claude/worktrees/`; `false`: everything happens in one folder, one session at a time |
| `reports` | `"docs/plans"` | the folder for reports of closed steps |
| `area_logs` | `"docs/areas"` | the folder for logs of rounds |
| `prompts` | `"docs/prompts"` | the folder for briefs and for prompts that are too long for one line |
| `history` | `"HISTORY.md"` | the history file |
| `limits.handoff_lines`, `limits.handoff_chars` | `150`, `15000` | the size of `HANDOFF.md`, which every session loads |
| `limits.handoff_row_chars` | `300` | one row of a plan or area in it |
| `limits.claude_md_lines` | `200` | the size of `CLAUDE.md` |
| `limits.status_block_chars` | `2000` | the size of a status block |
| `roles.<role>.use` | `true` | whether the project uses the `planner`, `manager`, `executor` or `director` |
| `roles.<role>.model` | `"opus"` | the model in the lines that start this role |
| `roles.<role>.effort` | `"high"`; planner `"xhigh"` | `low`, `medium`, `high`, `xhigh` or `max` |

The last two do not switch a running session: a session's model is chosen when it starts. They are what the skills write into
the lines that they give you to type.

A folder whose branch has no `corpo.json` uses the one that lies in the project's main folder without being in git, else the
shared branch's: `<name>` when it is a branch of yours here, or a fetched branch called dev, develop, main, master or trunk. Any
other fetched branch with a `corpo.json`, such as `ab/dev`, is taken for a colleague's: the project then counts as not set up for
you, and `corpo config` names the branch.

**Whose setup is it?** A clone also brings a colleague's `dev` along. Its settings hold, but when nobody with your git address
(`git config user.email`) ever committed `corpo.json` or `HANDOFF.md` on the shared branch, `corpo config`, `gather` and `check`
say who wrote them. A session then asks you once, before it commits to that branch: work with this setup, or make one of your own
(`/corpo:init`)? After your first commit there the note is gone. If you use two addresses, you get the question once too much.

When the file has a fault, all skills change nothing until it is corrected.

## The git rules
These are the defaults of a project that is set up. A project's own rules win; `/corpo:init` writes them into the section of
`CLAUDE.md`. **In a project that is not set up nobody agreed to them:** `/corpo:handoff` then writes and commits nothing, and the
planner, manager and executor ask once which branch is the base and whether they may commit and push on side branches.
- **You merge into the main branch.** No session commits to it. In a team whose members each have a shared branch of their own,
  the code reaches the team's branch by a pull request that takes over the code commits alone (`git cherry-pick`).
- **Finished work meets on the shared branch.** A plan's branch is merged there when the plan is done, on your word.
- **Sessions work on side branches,** and commit and push there without asking once the tests are green.
- **Documents alone go straight to the shared branch:** `HANDOFF.md`, `HISTORY.md`, areas, briefs. The exceptions stay on their own
  branch: a plan, and the log of a round while it is open.
- **Your unpushed commits stay yours.** When the shared branch has commits here that were not pushed, a session changes its
  documents in a temporary folder made from the remote's copy, and does not push or rebase yours.
- **Before a worktree is removed** the session names what git ignores in it, such as an `.env`: `git worktree remove` deletes
  that without a word.
- **Commit hooks run,** never `--no-verify`. Tools such as pre-commit move uncommitted files aside while they check; so a manager
  does not commit in a folder where an executor has uncommitted files, and does it when the executor has stopped.
- **`HANDOFF.md`, plans and areas are pushed, with your words in them.** Who can read the remote can read them. `"push": false`
  keeps them, and all commits of the sessions, on this computer until you push.
- **Files are added by name,** never with `git add -A`, because another session may have work in the same folder.
- **Nobody switches the branch of a folder in which another session may work,** and nobody forces a push.
- **One writer for each thing:** the manager the block, the director the rows in `HANDOFF.md`, the executor its report. Two
  writers would sooner or later disagree.
