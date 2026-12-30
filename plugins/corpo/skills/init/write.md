# Part 2: write what was agreed
Write what the proposal says, and nothing else. If something turns out to be different from what it says, stop and
ask.

## 1. The place
1. `git status --short`, `git branch --show-current` and `git log -1 --oneline`: has anything moved since part 1?
2. With a remote: `git fetch <remote>`. The base is the newest shared branch, `<remote>/<shared>`; when there is none
   yet, the newest main branch. Without a remote, or when the remote does not have the branch, it is the local one. If
   the local branch has commits that the remote's lacks (`git log --oneline <remote>/<branch>..<branch>`), ask whether
   the setup starts from them: then they are pushed with it.
3. If the shared branch is new and was agreed: `git branch --no-track <shared> <base>`. It holds nothing new yet.
4. The branch `corpo-setup`, or the name that was agreed:
   - **The folder is clean, on the main or shared branch, and no other session works in it:**
     `git switch --no-track -c corpo-setup <base>`.
   - **Otherwise** in a folder of its own, which leaves theirs as it is (`corpo config` prints `<main folder>`):
     `git worktree add --no-track -b corpo-setup "<main folder>/.claude/worktrees/corpo-setup" <base>`. Work in it
     from now on: `cd` there once, and write files with their full path. If `git check-ignore -q .claude/worktrees/x`
     failed in the project's folder, first add the line `.claude/worktrees/` to the file that
     `git rev-parse --git-path info/exclude` prints. If Windows says "Filename too long", do it again with
     `git -c core.longpaths=true`, also for the commands on that folder in your last message.

Never commit to the main or the shared branch in this session, and never merge.

Claude Code asks before every change under `.claude/`, whatever was allowed, and before the `corpo` and `git` commands
here. Tell the user in one line that these questions come, and that allowing them for this session is a fair answer.

## 2. The files
The templates give the shapes. Leave out empty sections, the guiding text in angle brackets, and roles that are not
used. **Never overwrite:** a file that exists is read first, kept, and added to.

| File | From | Mind |
|---|---|---|
| `.claude/corpo.json` | `templates/corpo.json` | `version`, `shared_branch` and `main_branch` always; other keys only when they differ from what `corpo config` calls a default: `remote` when it is not `origin`, `"push": false` if they chose that, `roles.<role>.model` for other models |
| `CLAUDE.md` or `.claude/CLAUDE.md` | `templates/claude-section.md` | exactly the text of the proposal, put in as `claude-md.md` says |
| `HANDOFF.md` | `templates/HANDOFF.md` | the goal and priorities in the user's words, dated; each area and what starts next. Only what is known. The dates are today's |
| the history file | `templates/HISTORY.md` | only if agreed; the first handoff that needs it makes it otherwise |
| `AREA-<topic>.md`, one for each area | `templates/AREA.md`, `templates/status-block-area.md` | the block first; Home is the shared branch; closed ideas from what the history shows was tried; what is not known stands there as "not measured yet". Its manager runs the measure at its first start |
| `<prompts folder>/<topic>-plan.md`, one for each first plan | `templates/planner-brief.md` | the goal in the user's words, what the study found, what they alone know |
| `.claude/rules/<part>.md` | `templates/rule.md` | the agreed lines, nothing more |
| `.claude/settings.json` | | merge into what is there: read the file, add the two entries to `permissions.allow`, keep every other key and its order. For colleagues, if agreed: `"extraKnownMarketplaces": {"corpo-claude": {"source": {"source": "github", "repo": "dirty-schnitzel/corpo-claude"}}}` and `"enabledPlugins": {"corpo@corpo-claude": true}` |
| `.gitignore` | | the line `.claude/worktrees/`, unless it is ignored already. Also with `"worktrees": false`: sessions make a temporary folder there |

**A file that the user keeps out of git is never committed.** It lies in the main folder, and git does not hold it;
`corpo survey` calls it private. Did your branch bring a file of that name, the merge would overwrite an ignored one
without a word. So no `git add -f` for it, and its part goes elsewhere, as the proposal says:
- `.claude/settings.json`: the entries go into `.claude/settings.local.json` in the main folder, the user's own file,
  added to what is there. (On Windows a session in a worktree does not read it and asks.)
- `CLAUDE.md`: as `claude-md.md` says. `HANDOFF.md`: ask whether its text may be committed. If so, they rename their
  file before the merge; if not, stop: sessions on other branches could not see it.

**A file that is not there, but that git would ignore** (some projects ignore all of `.claude/`), is added with
`git add -f`, if the proposal named it. If the user wants nothing under `.claude/` in git, write `.claude/corpo.json`
into the main folder and do not commit it: the `corpo` command finds it there from every worktree.

## 3. Check
- `corpo config`: no fault, and the values that were agreed. (WHOSE SETUP may still name a colleague until you commit.)
- `corpo check --no-fetch`: no fault that this setup caused. What it names that was there before (a CLAUDE.md over the
  limit) is told to the user, not repaired.
- `git diff --name-only --diff-filter=A <base>`, after `git add`, names the files that this branch adds: none may be
  one that `corpo survey` called private in part 1.
- `git status --short`: only the files of the proposal. For CLAUDE.md also the check at the end of `claude-md.md`.
- **Show the user the diff** of every file that existed before (`git diff <base> -- CLAUDE.md .gitignore ...`), as a
  code block in your message, before the commit: a command's output is folded away on their screen. It is what they
  agreed to, so go on without asking again.

## 4. Commit, and push if agreed
Add the files by name, never `git add -A`. One commit, in the project's own style of message. When there is a remote
and the user agreed: `git push -u <remote> <shared>` for a shared branch that you created, and
`git push -u <remote> corpo-setup`. If a push is refused, say so and give the line to type; the setup is complete
without it. With `"push": false` push nothing, and leave the push lines out of the last message.

## 5. The last message
On one screen, in plain words:
1. **What was written:** the branch, and a line on each file.
2. **How to take it over,** as lines to copy, with the real names, typed in the project's main folder:

       git switch <shared>
       git merge corpo-setup
       git push -u <remote> <shared>
       git worktree remove .claude/worktrees/corpo-setup

   Without the third line when there is no remote, without the last one when the setup had no folder of its own; look
   there first with `git status --short --ignored`, because the last line deletes ignored files without a word. By
   pull request instead: from `corpo-setup` to `<shared>`. The setup works in a folder once its branch has it: **the
   project's folder then stays on `<shared>`,** because a session loads the CLAUDE.md and HANDOFF.md of the branch it
   starts on.
3. **The first command to type after that,** one, with its model and effort from `corpo config`, in a new terminal in
   the project's folder:
   - a first plan: `claude --model <planner's model> --effort <planner's effort> "/corpo:planner <topic>"`
   - no plan but an area:
     `claude -n mgr-<topic> --model <manager's model> --effort <its effort> "/corpo:manager AREA-<topic>.md"`
   - neither: work as always, and type `/corpo:handoff` when a session ends
4. **To change the setup later:** `/corpo:init` again. **To undo it before the merge,** as lines, only those that
   apply:

       git switch <the branch that was checked out>            (the setup was written in this folder)
       git worktree remove .claude/worktrees/corpo-setup       (it had a folder of its own)
       git branch -D corpo-setup
       git push <remote> --delete corpo-setup                  (it was pushed)
       git branch -d <shared>                                  (this setup created it)
       git push <remote> --delete <shared>                     (this setup created and pushed it)

   Name what you added to a private file: that is taken out by hand.
