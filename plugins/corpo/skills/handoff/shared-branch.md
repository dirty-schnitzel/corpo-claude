# Changing a file on the shared branch
The shared branch is where the finished work of all plans meets, and where HANDOFF.md lives. Every session reads it,
so changes to its documents are small, committed by name and pushed at once. `<shared>`, `<remote>` and `<main>` are
`shared_branch`, `remote` and `main_branch` of `corpo config`. If that says "not set up", nobody agreed to this:
change nothing here. `<main folder>` is the path in the first line of `git worktree list`, wherever this session
stands.

1. `git fetch <remote>`, then `git worktree list`: which folder has `<shared>` checked out?
2. **A folder has it, and both `git status --short` and `git log --oneline <remote>/<shared>..<shared>` print nothing
   there:** in that folder `git pull --ff-only <remote> <shared>`, edit, `git commit -m "<subject>" -- <files>` (a new
   file needs `git add <file>` first), `git push <remote> <shared>`.
3. **Otherwise** use a temporary worktree, and leave the other folders as they are. Commits in that log are somebody's
   who has not pushed them yet, and your push would publish them. If they change the file that you want to change, ask
   the user to push them first, or two versions of it grow.
   - `git worktree add --detach "<main folder>/.claude/worktrees/tmp-shared" <remote>/<shared>`; the next lines are
     run in it (`git -C "<that path>" ...`)
   - edit, commit as in 2, `git push <remote> HEAD:<shared>`
   - `git status --short --ignored` prints nothing: `git worktree remove "<that path>"`, also when you expect to need
     it again, because a folder left behind stands in the way of the next session. If you find one, remove it under
     the same condition when `git log <remote>/<shared>..HEAD` in it is empty too; else leave it and take another name
     for yours
   - no folder has `<shared>`, but there is a local branch of that name: `git fetch <remote> <shared>:<shared>` moves
     it along. A folder that has it is now behind: tell the user.
4. **There is no remote, or it does not have `<shared>`** (`git ls-remote --heads <remote> <shared>` prints nothing):
   the same without fetch, pull, push and that log. In step 3 check the branch out itself:
   `git worktree add "<main folder>/.claude/worktrees/tmp-shared" <shared>`. If a folder with uncommitted files
   already has it, commit there, only your files by name, and only if they were not edited before you came. When there
   is a remote, say that `git push -u <remote> <shared>` brings the branch there; the user decides that.
5. **The push is rejected** because somebody was faster: fetch, then `git rebase <remote>/<shared>` in the temporary
   worktree, but `git merge --no-edit <remote>/<shared>` in any other folder, since a rebase there could rewrite
   commits of the user. Read the file again (your change may no longer be true), push. Never force. If the server does
   not let you push to it, push to a branch `docs-<what>` and tell the user to merge it.
6. **The shared branch does not exist, or it is the main branch:** if the project's CLAUDE.md says that documents are
   committed to it directly, steps 1 to 5 hold for it. Otherwise commit nothing to the main branch. On a side branch,
   change the file there and say so; otherwise show the user the text. Say that `/corpo:init` sets a shared branch up.

Never `git add -A`, and never switch the branch of a folder: another session may be working in it.
