# Changing a file on the shared branch
The shared branch is where the finished work of all plans meets, and where HANDOFF.md lives. Every session reads it,
so changes to its documents are small, committed by name and pushed at once. `<shared>`, `<remote>` and `<main>` are
`shared_branch`, `remote` and `main_branch` of `corpo config`.

1. `git fetch <remote>`, then `git worktree list`: which folder has `<shared>` checked out?
2. **A folder has it, and `git status` there is clean:** `git pull --ff-only`, edit, commit, push, all in that folder.
3. **No folder has it, or that folder has uncommitted files:** use a temporary worktree, and leave the other folders
   as they are.
   - `git worktree add --detach .claude/worktrees/tmp-shared <remote>/<shared>`
   - edit there; `git -C .claude/worktrees/tmp-shared commit -m "<subject>" -- <files>` (a new file needs
     `git add <file>` first)
   - `git -C .claude/worktrees/tmp-shared push <remote> HEAD:<shared>`, then
     `git worktree remove .claude/worktrees/tmp-shared`, also when you expect to need it again: a folder left behind
     stands in the way of the next session. If you find one, remove it when its `git status` is clean and
     `git log <remote>/<shared>..HEAD` in it is empty; otherwise leave it and take another name for yours
4. **There is no remote:** the same without fetch, pull and push. In step 3 check the branch out itself:
   `git worktree add .claude/worktrees/tmp-shared <shared>`. If a folder with uncommitted files already has it, commit
   there, only your files by name, and only if they were not edited before you came.
5. **The push is rejected** because somebody was faster: fetch, `git rebase <remote>/<shared>`, read the file again
   (your change may no longer be true), push. Never force. If the server does not let you push to it, push to a branch
   `docs-<what>` and tell the user to merge it.
6. **The shared branch does not exist, or it is the main branch:** if the project's CLAUDE.md says that documents are
   committed to it directly, steps 1 to 5 hold for it. Otherwise commit nothing to the main branch. On a side
   branch, change the file there and say so; otherwise show the user the text. Say that `/corpo:init` sets a shared
   branch up.

Never `git add -A`, and never switch the branch of a folder: another session may be working in it.
