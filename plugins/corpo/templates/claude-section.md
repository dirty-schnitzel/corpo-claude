# The section in CLAUDE.md

Every session loads this section, so it is short: under 40 lines. Copy what is inside the code block, without the fence;
`/corpo:init` finds the section again by its two markers. Fill in the angle brackets with the project's own names, except
`<topic>` and `<step>`, which stay. Then take away what does not hold here:
- the rows of roles that are not used, the AREA row when there are no areas, the folders that then stay empty;
- in the Git lines every default of which the project has its own rule: write that rule in its place. A project without
  worktrees needs no line on other sessions' folders.

For a branch of the user's own in a team's repository, the first Git line is this one instead:

```
- `<shared>` is one person's own branch: their finished work, areas and HANDOFF.md meet there. Nobody commits to `<main>`,
  the team's branch, and `<shared>` is never merged into it: a pull request starts from the newest `<main>` and takes over
  the code commits alone (`git cherry-pick`). When `<main>` has moved, it is merged into `<shared>`.
```

Add one of these lines to the Git lines where it holds, with the names filled in:

```
- `<remote>` is a fork; the team works in `<team's remote>`. New work builds on `<team's remote>/<main>`: fetch it and merge
  it into `<shared>` before a plan starts. A pull request starts from it and goes to it.
- Commits run hooks here (<which>), which may move uncommitted files aside for a moment. Where another session has
  uncommitted files in the folder, wait with the commit. Never `--no-verify`.
- Commit, but push nothing: `"push"` is false in `.claude/corpo.json`.
```

In the last case also drop "and push" from the line on side branches.

With only the handoff in use, the first paragraph, one line on `/corpo:handoff`, the Git lines and the import remain.
In `.claude/CLAUDE.md` the last line is `@../HANDOFF.md`. Without a remote, leave out `<remote>/`.

```
<!-- corpo:start -->
## Working with Claude Code sessions
Work is done in separate sessions, each with one role. What must last stands in files, never only in a conversation, so
that a fresh session can always go on. The `/corpo:` commands belong to a plugin (`/plugin marketplace add
dirty-schnitzel/corpo-claude`, then `/plugin install corpo@corpo-claude`). Where a `/corpo:` skill says something else than
this file, this file wins.

| What for | Type it in a new session |
|---|---|
| Work of several sessions, or where a measurement must decide | `/corpo:planner <topic>`: writes `PLAN-<topic>.md`, builds nothing |
| Approving a plan, answering its questions, keeping its state true | `/corpo:manager PLAN-<topic>.md`, open beside the work |
| Building one step of an approved plan | `/corpo:executor PLAN-<topic>.md <step>` |
| Improving a part that is never finished, one round at a time | `/corpo:manager AREA-<topic>.md` |
| What runs, what waits on the user, what comes first | `/corpo:director` |
| Ending a session so that a fresh one can go on | `/corpo:handoff` |
| A question about this way of working | `/corpo:help` |

A change that fits one session needs no role: an ordinary session makes it, on a side branch.

**Git**
- Finished work meets on `<shared>`. Nobody commits to `<main>`: the user merges `<shared>` into it.
- Sessions work on side branches. They commit and push there without asking once the tests are green (`<test command>`),
  files by name, never `git add -A`.
- Changes to documents alone, HANDOFF.md included, go straight to `<shared>`. Only a plan and the log of an open round
  stay on their own branch.
- Another session may be working in any folder: never switch its branch, never touch its uncommitted files.

**Where things are:** a plan in the root of its own branch, an area on `<shared>`; reports of closed steps in
`<reports>/`, logs of rounds in `<area logs>/`, briefs for planners in `<prompts>/`, finished work in `<history>`. The
models, branches and limits are in `.claude/corpo.json`.

**The present state,** rewritten at the end of a session, never extended. If this folder is not on `<shared>`, the text
below may be old: read `git show <remote>/<shared>:HANDOFF.md` instead.

@HANDOFF.md
<!-- corpo:end -->
```
