# Changing a file on the shared branch
The shared branch is where the finished work of all plans meets, and where HANDOFF.md lives. Every session reads it,
so changes to its documents are small, committed by name and pushed at once. `corpo config` prints the names used here:
`<shared>`, `<remote>` and `<main>` are `shared_branch`, `remote` and `main_branch`, and `<main folder>` is its line "The
main folder". Look at its other lines first:
- **"not set up":** nobody agreed to this. **UNSUPPORTED:** there is no folder to do it in. Change nothing here.
- **WHOSE SETUP:** ask the user the question that it prints, once in this session, and change nothing before they
  answer. When they work with this setup, what others wrote in HANDOFF.md stays; change only what your work changed.
- **NO PUSH:** start at 4.

1. `git fetch <remote>`, then `git worktree list`: which folder has `<shared>` checked out?
2. **A folder has it, and both `git status --short` and `git log --oneline <remote>/<shared>..<shared>` print nothing
   there:** in that folder `git pull --ff-only <remote> <shared>`, edit, `git commit -m "<subject>" -- <files>` (a new
   file needs `git add <file>` first), `git push <remote> <shared>`.
3. **Otherwise** use a temporary worktree, and leave the other folders as they are. Commits in that log are somebody's
   who has not pushed them yet, and your push would publish them. If they change the file that you want to change, ask
   the user to push them first, or two versions of it grow.
   - `<tmp>` is `<main folder>/.claude/worktrees/tmp-<your topic>-<hour, minute and second>`, a name that no other
     session has. If `git check-ignore -q .claude/worktrees/x` fails, first add the line `.claude/worktrees/` to the
     file that `git rev-parse --git-path info/exclude` prints.
   - `git worktree add --detach "<tmp>" <remote>/<shared>`. If git refuses because the folder is there, take another name.
     **Never use or remove a folder that you did not make:** it may be a running session's. Name an old one to the user.
   - edit, and commit as in 2 with `git -C "<tmp>" commit ...`. Only when that succeeded:
     `git push <remote> <hash>:refs/heads/<shared>`, with the hash that the commit printed. Never push `HEAD`: if the
     folder is gone, git takes that of the main folder.
   - `git -C "<tmp>" status --short --ignored` prints nothing: `git worktree remove "<tmp>"`, also when you expect to
     need one again.
   - no folder has `<shared>`, but there is a local branch of that name: `git fetch <remote> <shared>:<shared>` moves
     it along. A folder that has it is now behind: tell the user.
4. **NO PUSH, no remote, or the remote does not have `<shared>`** (`git ls-remote --heads <remote> <shared>` prints
   nothing): the same on the local branch, without pull, push and that log. In step 3 check the branch out itself:
   `git worktree add "<tmp>" <shared>`. If a folder with uncommitted files already has it, commit there, only your files
   by name, and only if they were not edited before you came and no commit hooks run here (they may move the other files
   aside); else ask the user.
   - NO PUSH, and the remote has the branch: `git fetch <remote> <shared>:<shared>` first brings yours up to it. Git
     refuses when a folder has it or when it has commits of its own: go on with the local one, and tell the user when
     `git log --oneline <shared>..<remote>/<shared>` shows news.
   - The remote only lacks the branch: say that `git push -u <remote> <shared>` brings it there; the user decides that.
5. **The push is rejected** because somebody was faster: fetch, then `git -C "<tmp>" rebase <remote>/<shared>`, but
   `git merge --no-edit <remote>/<shared>` in any other folder, since a rebase there could rewrite commits of the user.
   Read the file again (your change may no longer be true) and push; after a rebase the hash is a new one:
   `git -C "<tmp>" log -1 --format="%h %s"` must show your subject beside it. Never force. If the server does not let you
   push to it, push to a branch `docs-<what>` and tell the user to merge it.
6. **The shared branch does not exist, or it is the main branch:** if the project's CLAUDE.md says that documents are
   committed to it directly, steps 1 to 5 hold for it. Otherwise commit nothing to the main branch. On a side branch,
   change the file there and say so; otherwise show the user the text. Say that `/corpo:init` sets a shared branch up.

Never `git add -A`, never `--no-verify`, and never switch the branch of a folder: another session may be working in it.
