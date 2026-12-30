# corpo for Claude Code

One long Claude Code session forgets, fills up and loses its way when the work is bigger than one conversation. corpo splits
such work over several sessions, each with one job: one plans, one builds a step, one keeps the state and your decisions, one
tells you what comes next. What they know stands in plain text files in your git repository and not in a conversation, so
you can close any session, and a fresh one goes on from there.

```mermaid
flowchart LR
    you(["You: decide, approve, merge"])
    planner["Planner: measures and plans"]
    manager["Manager: one for each plan"]
    executor["Executor: builds one step"]
    director["Director: the overview"]
    plan[("PLAN-topic.md: steps, gates, status")]
    handoff[("HANDOFF.md: what is true now")]

    planner -- writes --> plan
    manager -- "keeps the state true" --> plan
    plan -- "its step" --> executor
    executor -- "its report" --> plan
    plan -- "status block" --> director
    director -- "one row a plan" --> handoff
    you -- answers --> manager
    director -- "your list, in order" --> you
```

A **gate** is what holds it together: each step has a table of numbers, written before the step is built, that decides whether
it is done. When a number is missed, the session stops and you decide.

## Install
You need git 2.23 or newer, Python 3.9 or newer (nothing else is installed) and Claude Code 2.1.292 or newer (built and tested
with 2.1.358). It is written for Windows, macOS and Linux, but has only been run on Windows so far.

In a terminal, **in the folder of your project**. bash, zsh, PowerShell 7:

    claude plugin install corpo --marketplace dirty-schnitzel/corpo-claude && claude --model opus --effort high "/corpo:init"

Windows PowerShell 5.1, which has no `&&`:

    claude plugin install corpo --marketplace dirty-schnitzel/corpo-claude; claude --model opus --effort high "/corpo:init"

An older Claude Code does not know this line; it takes [two](plugins/corpo/docs/troubleshooting.md#the-plugin-itself).

This installs it for you, in all your projects, and changes none of them: a project is set up only by `/corpo:init`, after
your yes. In a git project that is not set up it offers that once a day, until you answer "not in this project". To look
at it in one folder only, add `--scope local` after `install corpo`; it is then off everywhere else, also in the worktrees (the
extra folders that plans are built in). For everybody who works in a project there are
[two other lines](plugins/corpo/docs/troubleshooting.md#the-plugin-itself).

## What happens then
Claude Code may first ask whether you trust the folder ("No, exit" is preselected). Then `/corpo:init` looks at your project
and changes nothing, asks at most six questions, all at once, and proposes a setup on one page: which roles fit, which branch
finished work meets on, what is added to `CLAUDE.md`. That may be "you do not need this". After your yes it writes the setup on a
branch of its own, which you merge. Nothing existing is removed, and a file that you keep out of git stays out of it.

**Once it is set up, sessions commit and push without asking:** code to side branches, documents such as `HANDOFF.md` and areas to
the shared branch, never to your main branch. Plans and `HANDOFF.md` hold your words, so whoever can read the remote can read
them. The proposal asks about that; with `"push": false` everything stays on your computer until you push.

Before your yes nobody agreed to its git rules: in a project that is not set up, `/corpo:handoff` commits nothing, and the other roles
ask before their first commit.

## A day with it
1. `/corpo:director`: what runs, what waits for you, what to do first.
2. Answer the open questions in the managers' sessions, for example "1b".
3. Start an executor with the line that the manager gives you. It builds one step, and stops with its numbers.
4. For a new idea that is bigger than one session: `/corpo:planner <topic>`. Small things need no role at all.
5. `/corpo:handoff` at the end of any other session, so that the next one knows.

## The commands
| Command | What it does |
|---|---|
| `/corpo:init` | studies the project, proposes a setup, writes it after your yes. Later: repairs or changes it |
| `/corpo:help [question]` | where the project stands and which command fits now, or an answer to your question |
| `/corpo:planner <topic>` | settles the goal with you, measures, and writes `PLAN-<topic>.md` for you to approve |
| `/corpo:manager PLAN-<topic>.md` | goes through the plan with you, records your decisions, starts the steps, keeps the state |
| `/corpo:manager AREA-<topic>.md` | the same for an area: a part that is never finished, improved one measured change at a time |
| `/corpo:executor PLAN-<topic>.md <step>` | builds one step, runs its gate, reports |
| `/corpo:director` | one table over everything, your actions in order, how the plans affect each other |
| `/corpo:handoff` | writes down the present state so that a fresh session can go on |

A role is chosen with the session, so start it from the terminal: `claude --model opus --effort high "/corpo:director"`.
A small project uses only a part of this.

## Read more
- [The roles, and which command to type](plugins/corpo/docs/roles.md)
- [The files, the settings and the git rules](plugins/corpo/docs/files.md)
- [Why it is built this way, what it costs, and when not to use it](plugins/corpo/docs/why.md)
- [When something is wrong](plugins/corpo/docs/troubleshooting.md)
- [A filled-in example](plugins/corpo/docs/example/README.md): a plan, an area, a report of the director

## Update and uninstall
    claude plugin marketplace update corpo-claude
    claude plugin update corpo@corpo-claude

    claude plugin uninstall corpo@corpo-claude
    claude plugin marketplace remove corpo-claude

If you installed it with `--scope local` or `--scope project`, add that to the `uninstall` line. The files in your project stay;
[how to take them out](plugins/corpo/docs/troubleshooting.md#the-plugin-itself).

## Known limits
- `HANDOFF.md` describes one person's sessions. In a team each person uses a shared branch of their own and hands code to
  the team by pull requests; a common one is not solved in this version. When a clone brings a colleague's setup along, a session
  says whose it is and asks before it changes their files.
- With a fork it works on the fork only; where the team's branch comes in is a line in your `CLAUDE.md`.
- A bare repository with worktrees and `git init --separate-git-dir` are not supported.
- It does not save tokens. It costs some, and your attention: you approve the plans, decide at missed gates, and merge
  ([the numbers](plugins/corpo/docs/why.md)).
- Nobody has run it on macOS or Linux yet. If something does not work there, please open an issue.

## Licence
[Apache 2.0](LICENSE). What changed in which version: [CHANGELOG.md](CHANGELOG.md).
