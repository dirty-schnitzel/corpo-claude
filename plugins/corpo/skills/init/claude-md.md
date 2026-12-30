# Where the section goes
Claude Code loads `CLAUDE.md` or `.claude/CLAUDE.md` at the start of every session, with the files that it imports by a
line `@path`. The setup adds one section, between `<!-- corpo:start -->` and `<!-- corpo:end -->`, and removes nothing. Find
the case, name it in the proposal, and do it in part 2.

| What is there | What you do |
|---|---|
| **No `CLAUDE.md`, no `AGENTS.md`** | New `CLAUDE.md`: a title, two or three lines on what the project is, the test command, then the section. Only what the study showed. (`/init` of Claude Code writes a longer one; it can be run later.) |
| **No `CLAUDE.md`, but an `AGENTS.md`** | New `CLAUDE.md` with the line `@AGENTS.md`, an empty line, the section. The import is needed: as soon as there is a `CLAUDE.md`, Claude Code no longer reads `AGENTS.md` by itself. |
| **`CLAUDE.md` with text** | Append an empty line and the section. Not one line above changes, also when you would write it better. |
| **`CLAUDE.md` is one line, `@AGENTS.md`** | The same: append it there. `AGENTS.md` belongs to all coding agents, and this section is only for Claude Code. |
| **`CLAUDE.md` is a symbolic link** (`git ls-files -s CLAUDE.md` begins with `120000`; in a Windows checkout it often looks like a text file that holds only a path) | Writing through it would change the file it points to. Replace the link by a real file: `@<the file it pointed to>`, an empty line, the section. Claude then loads the same text as before. How, below. |
| **The text is in `.claude/CLAUDE.md`** | Append it there. An import counts from the file that holds it, so its last line is `@../HANDOFF.md`. Do not add a second file in the root. |
| **Both files** | The one that holds the project's rules; else the root. |
| **`CLAUDE.md` is there, but git does not hold it** (`corpo survey` calls it private) | The user keeps it out of git: never commit a file of that name, because the merge would overwrite theirs. Append the section to their file, in the main folder, and commit the other files. Worktrees lie below that folder, so Claude Code loads it there too. |
| **It has more than 200 lines already** | Append all the same. Say its length, that every session loads all of it and follows long files less well, and offer to sort it out in a session of its own. Do not trim it unasked. |
| **A section between the markers is there** | Replace what is between the markers; that text belongs to the setup. |

`CLAUDE.local.md` is the user's private file: leave it alone. If it contradicts the section, say so. `CLAUDE.md` files in
subfolders stay as they are. The user may name another place for the section; then it goes there.

## Replacing a link
In the folder where you write, with the link's target from `git cat-file -p HEAD:CLAUDE.md`:
1. `git rm --quiet CLAUDE.md` takes the link away, not the file it points to.
2. Write the new `CLAUDE.md`, then `git add CLAUDE.md`.
3. `git ls-files -s CLAUDE.md` must begin with `100644`. On Windows git otherwise keeps calling the file a link, and it
   breaks on every other computer. For the same reason commit what is staged (`git commit -m "<subject>"`), not
   `git commit -- CLAUDE.md`, and look again after the commit: `git ls-tree HEAD CLAUDE.md`.

## Before the commit
`git diff --numstat <base> -- CLAUDE.md` shows 0 removed lines. (1 is right when the old last line had no line end, and
for a link.) The file keeps its line endings.
