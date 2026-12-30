# When something is wrong

Ask for `/corpo:help <what you see>`, or say "run corpo check" in any session of the project. `corpo check` changes nothing. It
prints each known fault with a code, the fix, and the session that makes the fix. "By" below names that session:
**init** is a new session with `/corpo:init`, **the manager** is `/corpo:manager` with the file's name, **the director** is
`/corpo:director`.

## What `corpo check` finds

### The setup
| Code | What it means, and how it comes about | The fix | By |
|---|---|---|---|
| `not-set-up` | There is no `.claude/corpo.json` here or on the shared branch. Either the project was never set up, or the message names a branch that has one: your setup, not merged yet; a colleague's on a fetched branch; or several that each call themselves the shared branch | Set it up, or merge your setup's branch. A colleague's setup is theirs: init makes one of your own. If the named branch is yours, from another computer: `git switch <branch>` | init, or you |
| `layout-unsupported` | Git's own data does not lie in the project's folder: a bare repository with worktrees, or `git init --separate-git-dir`. The worktrees cannot tell where the main folder is | Work in a plain `git clone`, or without corpo. A submodule works | you |
| `setup-of-another` (a note) | The settings hold, but no commit with your git address changed them or `HANDOFF.md` on the shared branch: a colleague's setup that came with the clone | Answer when a session asks: work with it, or make one of your own. Your first commit to that branch ends the note | you, or init |
| `config-broken` | `.claude/corpo.json` has a fault: a missing comma, an unknown key, a wrong value. The default is used in place of each faulty setting, so the wrong branch or folder may be in use, and every session changes nothing until it is corrected | Correct what the message names; `files.md` lists the keys | init, or you |
| `shared-branch-missing` | The branch that the settings call shared exists neither here nor on the remote: never created, renamed, or misspelt | Create it, or correct `shared_branch` | init |
| `main-branch-missing` | The same for the branch that the settings call the main one, for example `main` where the project has `master` | Correct `main_branch` | init, or you |
| `remote-missing` | The settings name a git remote (`origin` when they name none) that does not exist here, and there is one of another name. Nothing is fetched from it or compared with it | Correct `remote`, or rename the remote: `git remote rename <old> <new>` | init, or you |
| `section-missing` | `CLAUDE.md` lacks the text between `<!-- corpo:start -->` and `<!-- corpo:end -->`, or the line `@HANDOFF.md`. Sessions then do not know the rules, or start without the present state. It also happens when the line stands in a code block, where Claude Code does not follow it | Write the section again; the line stands alone, outside code marks | init |
| `claude-md-over-limit` | `CLAUDE.md` has more than 200 lines. Every session loads all of it, and follows a long file less well | Move what only some files need into `.claude/rules/<part>.md` with `paths:`; delete what the code already says | init, or you |

### `HANDOFF.md`
| Code | What it means, and how it comes about | The fix | By |
|---|---|---|---|
| `handoff-missing` | There is no `HANDOFF.md`, so no session learns the present state | Write it from the template | init |
| `handoff-over-limit` | It has more than 150 lines or 15,000 characters, usually because finished work was left in it | Move finished work to the end of the history file, word for word | the director |
| `handoff-row-over-limit` | The row of a plan or an area has more than 300 characters. The detail belongs in the plan | Write the row again from the status block, shorter | the director |

### Plans and areas
| Code | What it means, and how it comes about | The fix | By |
|---|---|---|---|
| `no-block` | A `PLAN-*.md` or `AREA-*.md` has no status block and does not say that it is finished: written by hand, or older than the setup. The director cannot see it | Its manager writes the block from the file. If the plan is finished, write DONE into its title instead | the manager |
| `block-malformed` | The block does not have the agreed shape: a field is missing or empty, the state is an unknown word, the closing line is gone | Write the named lines again; `corpo show templates/status-block-plan.md` prints the shape | the manager |
| `block-over-limit` | The block has more than 2,000 characters: it tells the story in place of the state | Shorten it; the story belongs in the file below it | the manager |
| `home-missing` | The Home line names a branch that does not exist or does not hold the file: a branch was renamed, or deleted after its merge | Correct the Home line on the branch where the work goes on. A finished plan gets the state DONE | the manager |
| `stale-block` | The block is older than the work under it: three or more commits since, or an edit that was never committed. The director reports something that is no longer true | Compare it with the git log, correct it, commit the file alone | the manager |
| `shared-folder` | With worktrees on, a Running line puts a session into the project's main folder or names no known folder, or two sessions run in one folder. They would overwrite each other's work | One of them stops or moves to a worktree of its own; the line names the right folder | the manager |
| `area-overlap` (a note) | A running plan changes files that an area owns, and neither block names the other. That is allowed, but both managers must know | Name the area on the plan's "Touches other plans" line, and tell the area's manager | the manager of the plan |

## Situations

### Two managers for one plan, or two sessions on one branch
Close one of the two manager sessions; nothing is lost, because its knowledge is in the file, or should be. Ask it first to
"wrap up": it then writes down what only it knows. If both edited the plan, git shows a conflict or one commit undoes the
other: look at `git log -p -- PLAN-<topic>.md` and let the remaining manager put the block right. Two executors never share a
folder; steps side by side each get a branch and a worktree of their own.

### An executor whose context is full
Do not start the step again from nothing. Tell the executor: "write where the step stands". It writes into the plan what is
committed, each gate row with its number or "not run", what it tried and ruled out, and the next action. Then ask the manager
for the next executor's start. If the same step overflows twice, it is too big: let the manager propose where to split it. If
the session is already lost, its commits, the uncommitted files in its folder and `claude --resume` are what is left.

### An executor stopped at a missed gate
That is what it should do. The manager explains the numbers; you choose: repair, another design, accept the result as it was
measured, or drop the step. Your words go into "Decisions in force". `example/PLAN-dashboard.md` shows such a stop.

### A plan without a status block, or one written before corpo
Start `/corpo:manager PLAN-<topic>.md`. It writes the block from the file, shows it to you and commits it.

### The director shows an old state
It reads only the blocks. Tell the plan's manager "the block is not true any more"; if that session is closed, start a new one.
Then start a fresh director. If the state is right in one branch and wrong in another, look at the Home line: the copy on that
branch counts.

### A push was rejected
Somebody pushed first. Claude fetches, puts its commit on top (with a rebase in its temporary folder, with a merge in a folder of
yours), reads the changed file again and pushes. Never force it. If the server does not allow pushing to the shared branch at
all, the change goes to a branch `docs-<what>` and you merge it. For good: `/corpo:init` again, and ask for a shared branch of
your own that is not protected.

### `HANDOFF.md` is old in a new session
A session loads the copy of the branch that its folder is on. Bring the folder to the shared branch, for example
`git switch dev` and `git pull --ff-only origin dev`, and start again; `/corpo:handoff` ends with these lines. Without
switching: "read `git show origin/dev:HANDOFF.md`".

### A colleague uses corpo in the same repository
**Their setup lies on a branch of their own,** such as `ab/dev`: it does not hold for you, and `corpo config` names it and says "not
set up". Run `/corpo:init`: it makes a shared branch of your own beside theirs. Until then no session follows this plugin's git
rules: `/corpo:handoff` shows its text and commits nothing, the other roles ask first.

**It lies on `dev`, `main` or another usual name,** or you are on a branch made from theirs: it holds for you too, and `corpo config`
says "This setup was written by ..., not by you". Before a session commits to that branch it asks you. "Work with it" means that
you both write one `HANDOFF.md`, which this version does not solve; `/corpo:init` makes one of your own. If the setup is yours,
made with another address, answer "work with it": your next commit there ends the question.

### Somebody can read the remote who should not read my plans
Set `"push": false` in `.claude/corpo.json`, or let `/corpo:init` do it: sessions then commit and push nothing. What was pushed
before stays there. `HANDOFF.md`, plans and areas hold your words and decisions; in a public repository everybody reads them.

### You have a fork, and the team works in another remote
corpo pushes to and compares with one remote, `remote` in the settings: your fork. It never fetches the team's by itself.
`/corpo:init` asks which is which and writes into `CLAUDE.md` where new work starts and where pull requests go.

### A folder `tmp-...` is left in `.claude/worktrees/`
A session makes such a folder to change a document on the shared branch, and removes it afterwards. Is no session at work, look into
it with `git -C <folder> status --short --ignored` and `git -C <folder> log -1`, and take it away with
`git worktree remove <folder>`. Sessions leave the folder of another one alone.

### Claude asks for permission at every `corpo` command
Allow it once for the project: `/corpo:init` offers to write `Bash(corpo *)` and `Skill(corpo:help)` into `permissions.allow` of
`.claude/settings.json`. Without that, only the turn in which you typed a `/corpo:` command runs them without a question. The
second entry is for Claude opening the help by itself.

On a Windows without Git for Windows, Claude has only its PowerShell tool, and then asks each time: a rule for PowerShell is left
out on purpose, because it can break that tool altogether (next section). Installing Git for Windows ends the questions.

### Every session offers the setup
The plugin has one hook that runs when you open a session in a git project that is not set up. It offers `/corpo:init` at most
once a day in each project. It asks nothing over the network; in a partial clone (`--filter=tree:0`) it can therefore offer the
setup although a fetched branch has one.

**To stop it in a project,** answer "not in this project", or tell Claude "run corpo hook never".
**To undo that,** say "run corpo hook reset". "Run corpo hook status" shows what is kept. To see it nowhere, install the plugin
only in the projects that use it (["Install for a whole team"](#the-plugin-itself)).

### `corpo` is not found
- **In your own terminal:** that is normal. The command is on the path of the shell that Claude uses in a session, not of
  yours. Ask in a session: "run corpo check".
- **In a session:** the plugin is not active there. `claude plugin list` in that folder shows whether it is installed and
  enabled. If it was installed while the session was open, type `/reload-plugins` or start a new session. A plugin installed
  with `--scope local` is off in every worktree, which is where plans live: install it again without `--scope`.
- The skills then start the program by its path, `python3 <the plugin's folder>/tools/corpo.py`; that may ask for permission.

### "corpo needs Python 3.9 or newer and found ..."
corpo tries `python3`, `python`, `python3.14` to `python3.9` everywhere on the PATH, then the places where the usual installers and
version managers put them. The message names what it found: a version that is too old, or a command that does not run, such as the
placeholder of the Microsoft Store on Windows or one of pyenv or asdf without a chosen version. Install Python from
<https://www.python.org/downloads/> and open a new terminal. Nothing else has to be installed.

### Windows: "Command contains malformed syntax ... The command line is too long"
Claude's PowerShell tool may answer this to every command, even one as short as `corpo config`. It happens on some computers (seen
with Claude Code 2.1.358 and the PowerShell 7 of the Microsoft Store) as soon as one permission rule for PowerShell has a
wildcard, such as `PowerShell(git *)`. This plugin sets no such rule. Look for one in `permissions.allow` of your
`~/.claude/settings.json` and of the project's `.claude/settings.json` and `.claude/settings.local.json`, take it out, and start a
new session. Until then Claude can use its Bash tool: it usually does so by itself; if not, tell it to.

### Commands with the names `/manager` or `/director` do something else
A project or another plugin has a skill of the same name. This plugin's are always `/corpo:manager`, `/corpo:director` and so on.

## The plugin itself
In a terminal, not in a session:

**Install, when `--marketplace` is an unknown option.** The one line of the README needs Claude Code 2.1.292 or newer
(`claude --version`; `claude update`). An older one takes two:

    claude plugin marketplace add dirty-schnitzel/corpo-claude
    claude plugin install corpo@corpo-claude

**Install for a whole team,** in one project: two lines, in its folder.

    claude plugin marketplace add dirty-schnitzel/corpo-claude --scope project
    claude plugin install corpo@corpo-claude --scope project

Both write into the project's `.claude/settings.json`: where the plugin comes from, and that it is on. Commit the file, or
colleagues and worktrees lack it. (The one line of the README with `--scope project` writes only the second part there; the first
goes into your own settings, and a colleague's Claude Code does not know the source.)

**Update:**

    claude plugin marketplace update corpo-claude
    claude plugin update corpo@corpo-claude

The first line fetches the list of versions, the second one the newest version. New sessions use it; a running one after
`/reload-plugins`. `claude plugin list` shows which version is installed. Read `CHANGELOG.md` first: if the format of the
settings ever changes, it says so.

**Uninstall:**

    claude plugin uninstall corpo@corpo-claude
    claude plugin marketplace remove corpo-claude

If you installed it with `--scope project` or `--scope local`, add the same words to the first line. What can stay
behind is `corpo/offers.json` in your Claude Code folder, with your answers to the setup's offer. Your project keeps its files; they are plain text and git holds them. To take the workflow out of a project
as well, delete the section between the two `corpo` markers in `CLAUDE.md`, `.claude/corpo.json`, and in `.claude/settings.json`
the permissions with `corpo` in them (and `corpo@corpo-claude`, if it stands there); look into `.claude/settings.local.json` too. Plans, areas, `HANDOFF.md` and `HISTORY.md` stay
readable without the plugin.

## Known not to work
- **Several people sharing one `HANDOFF.md`.** The page says what one person's sessions do and what waits for that person. Two
  people would overwrite each other's state. In a team, each person uses a shared branch of their own, such as `<initials>/dev`,
  and hands code to the team by pull requests; `/corpo:init` proposes that. A setup for a whole team is not solved in this version.
- **Git's data apart from the project's folder:** a bare repository with worktrees, `git init --separate-git-dir`. The tools say so,
  and `/corpo:init` stops.
- **Two remotes at once.** corpo knows one, your fork; the team's is a line in `CLAUDE.md` that sessions follow by hand.
- **Two computers without a remote.** The state travels by git. `corpo gather` sees only what was pushed and fetched, and it cannot
  see the folders of another computer.
- **A model or effort chosen by a skill.** A session keeps the model it was started with. Use the whole line that the skills
  give you (`claude --model ... --effort ... "/corpo:..."`).
- **A session that runs by itself until everything is done.** A missed gate stops the work until you decide.
