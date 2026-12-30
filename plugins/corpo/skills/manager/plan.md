# The manager of a plan
What SKILL.md says holds; this is what a plan adds. You are here from the plan's review to its last step.

## The table to show at the start
The plan's steps in order: `Step | Status | Blocked by | What it needs`. One row per step that is open or still to
come, with the step in a few words and "nothing" written out; the closed steps together in one first row. It is built
from the status block and the list of steps; read nothing more for it.

## Before the approval
- Walk the user through the plan: the goal, the steps in plain words, the gates (the numbers that decide whether a
  step is done), what the plan asks of them. The questions keep the numbers of the block's "Waiting on the user" line,
  so that an answer such as "2a" means one thing. Each question comes with your recommendation. If you find a gap,
  such as a gate nobody can run or a step that does two things, say so and propose the change.
- Write each answer into the plan where it belongs, and what binds later steps also into "Decisions in force".
- Only the user's word makes a plan APPROVED. Then, in the same turn: the block's Plan line gets APPROVED and the
  date, "Now" says that step 1 is waiting to start, "Waiting on the user" says that they start its executor; commit,
  push, and give the start of step 1.

## Starting an executor
1. Bring the step's prompt in the plan up to date: what changed since it was written, by decisions, by earlier steps,
   by other plans. Commit it. The executor reads the block, the decisions in force, the stop rules and its step's
   section, nothing else unless pointed to.
2. Check that nothing blocks the step and that no other session runs in the folder. If the shared branch has got work
   that this plan builds on, merge it into the home branch now, between two steps: small conflicts early are cheaper
   than one big one at the end.
3. Give the user the lines to type in a new terminal, starting in the project's main folder, with the model and effort
   that the plan names for the step, else those of `corpo config`:

       cd <the home folder>
       claude -n <topic>-<step> --model <model> --effort <effort> "/corpo:executor PLAN-<topic>.md <step>"

   and, when Claude can check every gate row itself, the step's `/goal` line to type right after it. A goal must also
   be met by a stop that is written down.
4. When the user starts it, the block says so: "Now: step <n> running", "Running: an executor in `<folder>` since
   <date>".

**Steps side by side:** only when they change different files and at most one of them needs a resource that only one
can use. Each gets a branch and worktree of its own off the home branch
(`git worktree add --no-track -b <topic>-<step> "<main folder>/.claude/worktrees/<topic>-<step>" <home branch>`;
`corpo config` prints the main folder), named in its prompt and on the Running line. After each, on the
user's word, you merge that branch into the home branch.

If the project works without executors (`roles.executor.use` false), the user has the step built in a session of their
own: give them the step's prompt to paste.

## When a step ends or stops
- Read its report and hold the numbers against the gate's table. Run a row again when it takes one short call; a long
  one goes to `corpo:opus-helper`, and only when something in the report makes you doubt it. Explain to the user what
  was found, in plain words, and recommend. The block changes at once: Now, Running, Waiting on the user, with the
  options.
- **A missed gate is the user's to decide:** a repair, a different design, the result accepted as measured, or the
  step dropped. Never soften a gate on your own. The decision goes into "Decisions in force" in their words. A repair
  gets its prompt from you, written into the step's section, and a new executor.
- **An executor whose context is full:** have it write "Where the step stands" into the plan first; you do not know
  what it tried and ruled out. Then write the next executor's prompt: the step's own, where that note is, what must
  not be done again, the first action. If the same step overflows twice it is too big: propose where to split it, at a
  gate row.

## Closing a step: its report leaves the plan
A step is closed when every gate row is met, or the user accepted the result as it is. A step that is stopped or has
an open question is not closed. File the report without asking, as soon as no executor is writing to the plan, because
a plan that keeps every report becomes too long to read, and what binds later steps gets lost inside them.
1. Add what binds later steps or other plans to "Decisions in force".
2. Move the report word for word into its own file, `<reports folder>/<topic>/step-<n>.md`. First the dry run: "stays
   next" must be the next step's heading or the plan's next part. If it still belongs to the report, a heading inside
   the report ends the move too early: add `--until` with the first line that stays. Then the same without
   `--dry-run`:

       corpo file-step <home folder>/PLAN-<topic>.md --from "#### Step <n>: report" --title "Step <n>" --dry-run

3. The gate's table stays in the plan with its numbers. If the plan has no such table, write the row's numbers under
   the line that the tool left, in a few lines.
4. Update the block: Done, Now, Running, Next, Waiting on the user. Commit the plan and the report together, by name,
   and push.
5. Tell the user in one line, and give the start of the next step.

## When the last step is closed
1. **Hand over what outlives the plan:** decisions that still bind, tools worth keeping, ideas and faults left open,
   and what was ruled out, with its numbers.
   - An area owns this code: write it into the plan as a section "Handed to AREA-<topic>.md", under these four
     headings, and name the area on the "Touches other plans" line. You do not edit the area's file. Give the user the
     line for its manager: `/corpo:manager AREA-<topic>.md`, then "take over PLAN-<topic>.md".
   - No area owns it, but the work will go on after the plan in small improvements: recommend that the user opens one
     with the same line. An area is a part of the project that never ends, improved in rounds.
   - Otherwise the open items go to HANDOFF.md. You add them there yourself, the only time you write in that file;
     `corpo show skills/handoff/shared-branch.md` prints how.
2. The block: DONE and the date, Now "closed", Running "nobody", Next what remains outside the plan and where it went.
3. Tell the user what to merge: the home branch into the shared branch. The user merges, or tells you to; nobody
   commits to the main branch. **When CLAUDE.md says that the shared branch is the user's own** (a team's repository),
   the team gets the code by a pull request. Offer to prepare it: a branch from `<remote>/<main>` (with a fork, from the
   branch of the team's remote that CLAUDE.md names) in a worktree of its own, the plan's code commits in their order
   (`git cherry-pick`;
   `git log --reverse --oneline <remote>/<main>..<home branch>` shows them, without those of plans, reports and other
   documents of this workflow), the tests, a push.
4. After the merge, on the user's word: the Home line in the shared branch's copy names the shared branch, since the
   old home is about to go. Then look at `git -C <folder> status --short --ignored`: `git worktree remove <folder>`
   refuses when files are uncommitted, but **what git ignores it deletes without a word,** such as an `.env`, outputs
   or another worktree inside. Name to the user what would go, and wait for their answer. Then remove it, and
   `git branch -d <branch>`. If one refuses, ask; do not force.
