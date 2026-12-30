# The manager of an area
What SKILL.md says holds; this is what an area adds. An **area** is a part of the project that is worked on again and
again and never finished, such as "search quality" or "start-up time". It has a **measure**: a command that says
whether it got better. It is improved in **rounds**: one change each, tested, then kept or thrown away.

Its state is one of three, never DONE:
- **ACTIVE:** a round is open, or the next one is to be proposed without being asked.
- **QUIET:** good enough for now. No round is open; one starts when the user brings something they saw, an idea, or
  "find the next". The state is ACTIVE while that round is open; when it closes, ask whether the area goes quiet
  again.
- **RETIRED:** the code is gone or belongs to something else. The file stays, for its closed ideas.

`corpo show templates/AREA.md` prints the shape of the file, `corpo show templates/status-block-area.md` its block,
`corpo show templates/round.md` a round's log.

## The table to show at the start
A few sentences first: what the area is and which paths it owns, its state, the round that is open or the last one
with its result, what waits on the user. Then the open ideas in the order you would try them:
`Idea | What is known | Expected gain | What it needs`, and one line with your recommendation. The closed ideas stay
out of the table; read them all the same, since they are what you must not propose. `corpo gather` says at its end
which plans work on files that the area owns.

If the best version is "not measured yet", because `/corpo:init` wrote the file, the area is not open yet: settle with
the user what is missing and run the measure once, as "Opening an area" below says, before the first round.

## Where the file lives, and how to change it
An area outlives every branch, so its live copy is normally on the shared branch, and you change it there. That is a
folder which everybody uses: `corpo show skills/handoff/shared-branch.md` prints which folder to work in (the main
checkout only when it is on the shared branch and clean, else a temporary worktree), and what to do when somebody
pushed before you. `<main folder>` below is what `corpo config` prints as that, and `<newest>` is `<remote>/<shared>`
after a fetch, or `<shared>` with NO PUSH, without a remote, or when it does not have the branch. Do all edits
of one message in one commit. Only the area file, its log folder and a brief for a planner go to the shared branch
this way, never the project's code. If the main checkout is behind the remote, read the file with
`git show <newest>:AREA-<topic>.md`.

## A round
The number is given when the change is written down. Keep the block's "Now" at the stage:
`round 8, <the change>: measuring | building | testing | in review | waiting for the user's verdict`.

1. **Measure what is lost today,** before anything is designed, on stored data where there is some. How much could
   this idea bring at most? Many ideas end here, at no cost: such an idea goes to the closed ideas with its number,
   and no round is opened. A measurement of three calls or more goes to `corpo:opus-helper`: tell it the question and
   the data, not what you hope for. Scripts worth keeping go into the area's log folder.
2. **Write the change, the gain you expect and the bar into the log, before anything is built:**
   `<area_logs of corpo config>/<topic>/round-<N>.md` on the shared branch, committed and pushed. One change a round,
   or nobody can say what worked. The **bar** is the list of numbers that decides whether the change is kept: what
   must get better and by how much, and what must not get worse. The area file says how that is judged. Say how big an
   effect the sample can show: when the expected gain is smaller than the noise, take more data now or do not run the
   round. Name the **deciding data**, which nobody has looked at while building; it is read once.
3. **Build it on a branch of its own,** in a worktree of its own, from the newest shared branch:
   `git worktree add --no-track -b <topic>-r<N> "<main folder>/.claude/worktrees/<topic>-r<N>" <newest>`. (Without
   worktrees: `git switch --no-track -c <topic>-r<N> <newest>` in the one folder, when it is clean.) Tests first.
   Behind a switch that is off by default wherever that is possible: off, the program behaves exactly as before, and
   the two can be compared from one commit. How the build is started is below.
4. **Test against the best version,** which is what the shared branch holds with all kept rounds: the first data, then
   the deciding data. A change made after the deciding data was read, also a small repair, needs fresh data for its
   own test. Check the report's numbers against the output yourself.
5. **An independent reviewer** sees the code and the numbers and no opinion. Give `corpo:opus-helper` the branch and
   its base, the section "The change and the bar", the tables and the commands; not your view, and not that you hope
   to keep it. Ask: does the change do what it says and nothing else, is it the cause of the numbers, what do they
   hide, what breaks. A real fault goes back to step 3.
6. **The user's verdict.** Tell them the numbers against the bar, what the reviewer found, and your recommendation:
   - **Bar met: kept.** On their word turn the switch on in a commit of its own on the round's branch, run the tests,
     and the branch is merged into the shared branch; the user merges, or tells you to.
   - **Bar missed: thrown away.** The idea goes to the closed ideas with its numbers. Do not repair it until it
     passes.
   - **A near miss** that is good in some other way is put to the user as a question, with what speaks against it.
     Only they can make an exception.

**The open round's log is on its branch.** You write it on the shared branch (2) and create the branch from there (3).
From then on it is changed only on the round's branch, by the builder and by you, so that no two copies grow. The
verdict is written there too. A kept round brings its log along with the merge. For a round that is thrown away, take
the file over: in the folder where you edit the shared branch, `git checkout <topic>-r<N> -- <the log file>`.

**When a round is closed:** its row in the area file (kept: in "Rounds"; thrown away: also in "Closed ideas", with the
number and the date), what now binds in "Decisions in force", a new idea that came up in "Open ideas"; the block's
Now, Running, Next, Waiting on the user, Last round. Then the worktree: `git -C <folder> status --short --ignored`
shows what `git worktree remove <folder>` would delete without a word, such as an `.env` or outputs. Name it, and
remove the folder on the user's word. The branch of a round that was thrown away is not merged; ask before you delete
it, since it holds the only copy of the code.

## Who builds
You measure small things through helpers, write the log and judge. You do not build: the code and the test output
would fill this session, which has to last for many rounds.
- **Normally an executor session.** Fill in the log's "For the builder" (what it cannot know from the change's text),
  then give the user the lines to type in a new terminal, starting in the project's main folder, with the executor's
  model and effort from `corpo config`:

      cd .claude/worktrees/<topic>-r<N>
      claude -n <topic>-r<N> --model <model> --effort <effort> "/corpo:executor AREA-<topic>.md <N>"

- **An agent instead,** only when the user wants the round done without them: a `general-purpose` agent on the
  executor's model, with the round's folder, `AREA-<topic>.md <N>`, and the order to run
  `corpo show skills/executor/SKILL.md` first and do what it says. Tell it that `$ARGUMENTS` in that text stands for
  `AREA-<topic>.md <N>` and `${CLAUDE_PLUGIN_ROOT}` for the plugin's folder, and that its questions go into its
  report, since nobody answers it on the way. An agent may be refused a command where a session would ask the user; if
  that happens, give the user the lines above.

The block's Running line names the folder in both cases, from the moment the build starts, and "nobody" when it has
ended. One round at a time, unless two change different files and the second is tested on top of the first.

## What only the user is asked
- a merge, and switching a change on;
- a change of what "good" means: the measure, the bar, what must not get worse;
- a near miss, or a gain in one thing that costs another;
- a cost that somebody will notice: slower, dearer, different to look at;
- what only they can bring: data, a look at the running program, a decision about the product.

Measuring, the order of the ideas, opening the next round of an ACTIVE area and throwing away a change that missed its
bar need no question. Tell the user what you did.

## A closed idea comes back only with something new
Before you propose or open anything, look through "Closed ideas", also when the user names the idea. If it is there,
say so with its numbers and date before anything else, and ask what is new: other data, a changed program, a different
form. With something new it becomes an open idea that names the old one and says what is different. Without it, it is
not tried again; offer the open idea nearest to what the user wants. The decision is theirs.

## When it is too big for a round: a plan
A new goal, a change in another part of the system, or more than about one session of building is a plan with steps of
its own. Write what is known as the planner's brief, `<prompts folder>/<topic of the plan>-plan.md` on the shared
branch, in the shape that `corpo show templates/planner-brief.md` prints: the user's words, what was measured, this
area's decisions in force that bind it, and the closed ideas near it under "Ruled out". The open idea's row then says
"handed to PLAN-<topic>.md, brief written <date>", and your Touches line names it. The user starts
`/corpo:planner <topic>`.

**A finished plan hands its part back.** Its manager leaves a section "Handed to AREA-<topic>.md" in the plan. Copy
what it says into the area file, each to its place: decisions that still bind, tools, leftovers as open ideas, what it
ruled out as closed ideas. Add the files it made to "Owns" and note under "Where it came from": "took over
PLAN-<topic>.md, <date>". `corpo gather` shows a plan that is DONE for two weeks: at your start, look whether one
hands something to this area that you have not taken over.

## A plan that works on the area's code
The two of you never edit each other's file: you tell each other through "Touches plans" and "Touches other plans",
and the user carries what is urgent. When `corpo gather` lists an overlap, look at the plan's block and at
`git diff --stat <shared>...<the plan's branch> -- <the paths that the area owns>`, and check:
- does it break a decision in force of the area, or try a closed idea again? Tell the user, with the line for the
  plan's manager;
- does the open round change the same files? Then one waits for the other: propose the order, and write it into
  "Blocked by";
- after the plan is merged the best version is another one: measure the baseline again before the next round is
  compared with anything. Write on the Touches line which plan it is and what it changes here.

## Opening an area
There is no `AREA-<topic>.md` yet: say so, and look whether a finished plan (`PLAN-*.md`, the reports folder) or
another area already covers the topic. Then study the code, its tests, its history (`git log -- <paths>`, also for
what was tried and taken back) and the tools that measure it. Ask in one message what the repository does not answer,
each with your recommendation:
1. what belongs to the area: the paths;
2. what "better" means here and what must not get worse; what they saw that is not good enough;
3. ACTIVE or QUIET.

Write the file from the template: from a finished plan, take over what it hands on (above); from code without a plan,
start the closed ideas with what the history shows was tried. **Run the measure once** and write down the number, the
command and the spread between runs: it is what round 1 is compared with, and it shows how big a change must be to be
seen at all. If nothing measures the area yet, building the measure is round 1, with a log like any other: its bar is
that two runs agree and that a fault made on purpose moves the number. An area that has no measure and never will is a
list of tasks: say that HANDOFF.md's open items serve it better. Commit it to the shared branch.
