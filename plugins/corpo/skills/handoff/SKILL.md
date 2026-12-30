---
name: handoff
description: Wrap up a session so that a fresh one can go on - rewrite HANDOFF.md to the present state, move finished work to the history file, or leave the state in the plan when the session works on one, then commit. Use when the user says "handoff", "update handoff", "wrap up", "I will start a new session", "the context is getting big" or asks for the prompt for the next session, and at the end of a session that changed what is true about the project.
argument-hint: "[what the next session should do]"
allowed-tools: Bash(corpo *)
---
# Handoff: leave the repository so that a fresh session can go on

The user's note for this handoff (may be empty): $ARGUMENTS

## Where the repository stands
Look first: `git status --short --branch` (the branch and what is not committed) and `git log -5 --oneline`.

`corpo config` prints the settings: the shared branch, the folders, the limits. Run each `corpo` command plainly and
on its own, because that form is allowed without a question; only when the shell answers that `corpo` is not found,
use `python3 "${CLAUDE_PLUGIN_ROOT}/tools/corpo.py"` (or `python`) in its place. Mind these answers:
- **"This project is not set up":** nobody agreed to this plugin's git rules. Write no file, commit nothing, push
  nothing. Do steps 1 and 2, then put the text that HANDOFF.md would hold into your message
  (`corpo show templates/HANDOFF.md` prints its shape), offer to save it as a file where the user says, and name
  `/corpo:init`, which sets the project up. (Did the user allow this session to commit on a plan's side branch, the
  plan's own file may still be committed there.)
- **A line with FAULT:** the branches and folders it prints may be the wrong ones. Change nothing until it is
  corrected.
- **WHOSE SETUP:** HANDOFF.md is somebody else's page. Do steps 1 and 2, then ask the question that the line holds, and
  wait: before the answer write no file, commit nothing and make no folder. (Only a plan's own file on its side branch
  may be written.) Recommend a setup of their own while that colleague still works here, because HANDOFF.md tells one
  person's state. Do they work with this one, what others wrote in it stays.
- **NO PUSH:** commit as below, and skip every push.

## Which kind of session is this?
- **It works on a plan or an area** (`PLAN-*.md`, `AREA-*.md`): the state belongs into that file, not into HANDOFF.md,
  because two copies of a state drift apart. An executor leaves its step's report there; the manager keeps the status
  block true; the director writes HANDOFF.md's row from that block. Do steps 1, 2, 5 and 6, and say in step 6 that the
  plan holds the state. A manager also follows "Before this session is cleared" of its own skill.
- **It belongs to no plan** (looking into something, a small repair): do all steps, for the parts of HANDOFF.md that
  belong to no plan. The rows of plans and areas are the director's. (Only when `roles.director.use` is false: the
  session that ends writes the row of the plan it worked on.)

## The one rule
HANDOFF.md is the present state, loaded into every session. **Rewrite it; never append to it.** A dated story of what
this session did does not belong there, only what is true now and what comes next. Its limits are 150 lines and 15,000
characters (`limits` in the settings); if it grows past them, something in it belongs elsewhere:

| What it is | Where it goes |
|---|---|
| True until a decision changes: a rule of the user, the environment, a command | CLAUDE.md, with the date; a rule about one part of the code: `.claude/rules/<part>.md` |
| True now, or next, and owned by no plan: what is open, who waits for whom | HANDOFF.md |
| A plan's progress: a step's result, a gate's numbers | that `PLAN-<topic>.md`, in the step's section |
| How a tool or a part of the code works | its own docs: the docstring, the README |
| Finished work, old numbers, a decision that was replaced | the history file (`HISTORY.md`), at its end, word for word |

## Steps
1. **Check before writing.** If code changed, run its tests and quote the result. Name what is left uncommitted or
   half done. Never report a check as passed that was not run. **A plan's step that stops unfinished:** before
   anything else write "Where the step stands" under the step's report heading in the plan: what is committed and
   which files are not, each gate row with its number or "not run", what was tried and ruled out and why, scripts and
   outputs with their paths, the next action. Only this session knows these.
2. **Sort what is new** by the table. A lasting rule enters CLAUDE.md or `.claude/rules/` only when the user stated it
   or agreed to it; otherwise it stands in HANDOFF.md as proposed.
3. **Rewrite HANDOFF.md in place,** from the shared branch's newest copy; `corpo show skills/handoff/shared-branch.md`
   prints how to change a file there. Keep its sections and replace what changed. Each next step names what, its
   branch, the model and effort to run it with, and where its prompt is. If there is no HANDOFF.md yet,
   `corpo show templates/HANDOFF.md` prints its shape: fill in what you know, leave out empty sections, and say that
   `/corpo:init` makes sessions load it.
4. **Move what is finished to the end of the history file,** word for word, under
   `## <date> - <topic> (moved from HANDOFF.md)`. If there is no such file, start it with what
   `corpo show templates/HISTORY.md` prints. Nothing is ever deleted from it. If you are not sure that something is
   finished, keep it in HANDOFF.md under the open items. Keep the file's line endings.
5. **Commit and push** without asking, your files by name. HANDOFF.md and the history file go to the shared branch in
   one commit; code and plans stay on their side branch (`git push -u <remote> <branch>`). Never commit to the main
   branch. **Uncommitted code on the main or shared branch, or on no branch at all** ("detached"): propose
   `git switch -c <name>`, which takes the files along, wait for the yes, and commit nothing before it. (Where
   CLAUDE.md says that code is committed there directly, that rule wins.) Without a remote there is no push: say so.
6. **Tell the user** in at most ten lines of plain technical English: what is done, with its numbers; what comes next;
   what waits for them; and **how to start the next session,** as lines to copy into a new terminal:

       cd <the folder>
       claude --model <model> --effort <effort> "/corpo:<role> <argument>"

   The folder matters, because a session loads the HANDOFF.md of the branch that its folder is on: a plan's home folder
   for its executor, otherwise the main folder, on `<shared>`. If it is on another branch, put the lines that bring it
   there in between (`git switch <shared>`, `git pull --ff-only <remote> <shared>`). Model and effort are what the plan
   names for the step, else those of `corpo config`. No role comes next: `claude` alone, and the sentence to type in it.
   Most steps need one line. A step that needs more gets a file, `<prompts folder>/<name>.md`: the goal, what to read, the branch, what "done" means, what to
   leave alone. Such a file is deleted once its session is done.

## Do not
- Do not copy this session's log into HANDOFF.md, and do not leave older "next steps" standing beside the new ones.
- Do not drop a decision of the user: it moves to CLAUDE.md, a rules file, a plan or the history file.
- Do not edit another session's branch or files to make the state look tidy: name them instead.
