# Part 2: write what was agreed
Write what the proposal says, and nothing else. If something turns out to be different from what it says, stop and ask.

## 1. The place
1. `git status --short`, `git branch --show-current` and `git log -1 --oneline`: has anything moved since part 1?
2. With a remote: `git fetch <remote>`. The base is the newest shared branch, `<remote>/<shared>`; when there is none yet,
   the newest main branch. Without a remote it is the local branch.
3. If the shared branch is new and was agreed: `git branch --no-track <shared> <base>`. It holds nothing new yet.
4. The branch `corpo-setup`, or the name that was agreed:
   - **The folder is clean, on the main or shared branch, and no other session works in it:**
     `git switch --no-track -c corpo-setup <base>`.
   - **Otherwise** in a folder of its own, which leaves theirs as it is:
     `git worktree add --no-track -b corpo-setup .claude/worktrees/corpo-setup <base>`. Work in it from now on: `cd` there
     once, and write files with their full path. If `git check-ignore -q .claude/worktrees/x` failed in the project's
     folder, first add the line `.claude/worktrees/` to `info/exclude` in the folder that
     `git rev-parse --git-common-dir` prints. If Windows says "Filename too long", do it again with
     `git -c core.longpaths=true`, also for the commands on that folder in your last message.

Never commit to the main or the shared branch in this session, and never merge.

Claude Code asks before every change under `.claude/`, whatever was allowed, and before the `corpo` and `git` commands
here. Tell the user in one line that these questions come, and that allowing them for this session is a fair answer.

## 2. The files
The templates give the shapes. Leave out empty sections, the guiding text in angle brackets, and roles that are not
used. **Never overwrite:** a file that exists is read first, kept, and added to.

| File | From | Mind |
|---|---|---|
| `.claude/corpo.json` | `templates/corpo.json` | `version`, `shared_branch` and `main_branch` always; other keys only when they differ from what `corpo config` calls a default |
| `CLAUDE.md` or `.claude/CLAUDE.md` | `templates/claude-section.md` | exactly the text of the proposal, put in as `claude-md.md` says |
| `HANDOFF.md` | `templates/HANDOFF.md` | the goal and priorities in the user's words, dated; each area and what starts next. Only what is known. The dates are today's |
| the history file | `templates/HISTORY.md` | only if agreed; the first handoff that needs it makes it otherwise |
| `AREA-<topic>.md`, one for each area | `templates/AREA.md`, `templates/status-block-area.md` | the block first; Home is the shared branch; closed ideas from what the history shows was tried; what is not known stands there as "not measured yet". Its manager runs the measure at its first start |
| `<prompts folder>/<topic>-plan.md`, one for each first plan | `templates/planner-brief.md` | the goal in the user's words, what the study found, what they alone know |
| `.claude/rules/<part>.md` | `templates/rule.md` | the agreed lines, nothing more |
| `.claude/settings.json` | | merge into what is there: read the file, add the three entries to `permissions.allow`, keep every other key and its order. For colleagues, if agreed: `"extraKnownMarketplaces": {"corpo-claude": {"source": {"source": "github", "repo": "dirty-schnitzel/corpo-claude"}}}` and `"enabledPlugins": {"corpo@corpo-claude": true}` |
| `.gitignore` | | the line `.claude/worktrees/`, when worktrees are used and it is not ignored yet |

If git ignores one of these files (`corpo survey` names them; some projects ignore all of `.claude/`), add it with
`git add -f` and tell the user.

## 3. Check
- `corpo config`: no fault, and the values that were agreed.
- `corpo check --no-fetch`: no fault that this setup caused. What it names that was there before (a CLAUDE.md over the
  limit) is told to the user, not repaired.
- `git status --short`: only the files of the proposal. For CLAUDE.md also the check at the end of `claude-md.md`.
- **Show the user the diff** of every file that existed before (`git diff <base> -- CLAUDE.md .gitignore ...`), as a code
  block in your message, before the commit: a command's output is folded away on their screen. It is what they agreed to,
  so go on without asking again.

## 4. Commit, and push if agreed
Add the files by name, never `git add -A`. One commit, in the project's own style of message. When there is a remote and
the user agreed: `git push -u <remote> corpo-setup`, and `git push <remote> <shared>` for a shared branch that you
created. If a push is refused, say so and give the line to type; the setup is complete without it.

## 5. The last message
On one screen, in plain words:
1. **What was written:** the branch, and a line on each file.
2. **How to take it over,** as lines to copy, with the real names. Merged by hand: `git switch <shared>`,
   `git merge corpo-setup`, `git push`, and `git worktree remove .claude/worktrees/corpo-setup` when it had its own folder
   (before the merge if it is in the way). By pull request: from `corpo-setup` to `<shared>`. The setup works in a folder
   once its branch has it: **the project's folder then stays on `<shared>`,** because a session loads the CLAUDE.md of the
   branch it starts on.
3. **The first command to type after that,** one, with its model and effort from `corpo config`, in a new terminal in
   the project's folder:
   - a first plan: `claude --model <planner's model> --effort <planner's effort> "/corpo:planner <topic>"`
   - no plan but an area: `claude -n mgr-<topic> --model <manager's model> --effort <its effort> "/corpo:manager AREA-<topic>.md"`
   - neither: work as always, and type `/corpo:handoff` when a session ends
4. **To change the setup later:** `/corpo:init` again. To undo it before the merge: delete the branch.
