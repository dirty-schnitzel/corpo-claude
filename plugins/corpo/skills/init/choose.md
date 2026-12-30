# What fits this project
Propose what the next weeks' work needs, not everything there is. Each role costs the user attention: another session to
open, another file to keep true. A role left out can be added later with `/corpo:init`; a role that nobody uses makes the
whole setup look like paperwork.

## The roles
| Role | It earns its place when | Leave it out when |
|---|---|---|
| **Handoff** (`/corpo:handoff`): ends a session by writing the project's present state into HANDOFF.md, which every session loads | work goes on over more than one session. Nearly always | the project is finished and touched a few times a year |
| **Planner:** measures, then writes a plan with steps, each with a gate, a table of numbers that decides whether it is done | a piece of work takes several sessions, or nobody knows yet which way is right | the work is small independent changes |
| **Executor:** builds one step of a plan, stops with the numbers when its gate is missed | there are plans | there are none |
| **Manager:** stays open beside a plan or area, records the user's decisions, keeps the state true | plans have more than two or three steps, or two sessions work at once; always for an area | one plan at a time, one session at a time: planner and executor then do its part themselves |
| **Director:** one table over everything that runs, and the user's actions in order | two or more plans or areas run at once | one thing runs at a time: HANDOFF.md says the same |

In `corpo.json` a role that is left out has `"use": false`. The other sessions then take over its part, and the CLAUDE.md
section does not name it.

Typical results. They are where to start from, not a formula:
- **Almost finished, a handful of commits a year:** "You do not need this plugin here." Say it, with the numbers. Offer
  `corpo hook never`, run on their yes: then the plugin does not ask again in this project. Stop there if they agree.
- **A small project, one person, one session at a time:** handoff alone, or planner, executor and handoff when one larger
  piece of work is coming. `"worktrees": false`. No manager, no director, no areas.
- **One person, several pieces of work at once:** all roles, worktrees on, one or two areas at most.
- **A team's repository:** what this one user will do with it, by the lines above, and the section on teams below.

## Areas
An **area** is a part of the project that is worked on again and again and never finished, such as "search quality" or
"start-up time". Propose one only when both are true: the history shows the work coming back to it (say how often), and
there is a **measure**, a command that says whether it got better, or one that could be built in a session. A busy folder
is not an area; a bug list is not one either. None is a good answer, and more than two at the start is too many. Without
an area worth it, leave the word out of the proposal but for one line.

## First plans
From the user's answer about the next weeks, not from your own ideas: at most two, each one topic. For each you write a
brief in part 2, which a planner session starts from. Work that is one session long is no plan: say that an ordinary
session does it.

## Rules files
`.claude/rules/<part>.md` with `paths:` is loaded only when a session touches those files. Propose one when a rule holds
for one part of the code and is known to be true: the documents say it, CI enforces it, or the user told you. Do not
invent rules, do not repeat what CLAUDE.md, a linter or the code already says. None is a good answer.

## Rules that the project already has
They win. Look for: ask before committing; the form of a commit message or a branch name; pull requests only; who may
push where; a skill of their own that commits, runs tests or opens pull requests. Write their rule into the Git lines of
the section, in place of this plugin's default, and name their skill there. Settings follow: an existing `develop` is the
`shared_branch`; another folder for documents changes `reports`, `area_logs`, `prompts` or `history`.

An existing `HANDOFF.md` stays: its text is kept, and missing parts of the shape in `templates/HANDOFF.md` are added.
If it is another kind of document, or over the limits, say so and ask.

**The branch where finished work meets is protected** (changes only by pull request): sessions could not write HANDOFF.md,
areas or briefs there. Recommend a separate, unprotected branch for them, such as `<initials>/dev`, as `shared_branch`: the
setup "for this user only" below. If they do not want one: no areas and no director, and each change of HANDOFF.md is a pull
request; say that this is slow.

**Everything is committed to `main` directly and the user wants it to stay so:** then `shared_branch` and `main_branch`
are both `main`, and the section says that sessions commit documents there, and code too if they say so.

**A fork** (one remote is the user's, the other the team's): `remote` is the one that sessions push to, the user's own. The
shared branch lives there, as for "this user only" below, and the section's Git lines say which branch of the team's
remote plans build on and pull requests go to; `templates/claude-section.md` has the line.

## Several people in one repository
HANDOFF.md tells the state of one person's sessions. Several people sharing one is not supported yet, so ask who the
setup is for:
- **For this user only (recommend it):** a shared branch of their own, such as `<initials>/dev`, made from the branch the
  team works on. HANDOFF.md, the plans and the CLAUDE.md section live on it and on the branches made from it; the team's
  branches never see them. `main_branch` is the team's branch. The section gets the Git lines "for a branch of the
  user's own", which `templates/claude-section.md` holds: the code reaches the team by pull requests with the code commits
  alone. The workflow commits its own files apart from the code, so that this works.
- **For everybody:** the setup goes in through a pull request like any other change, `shared_branch` is the branch the
  team works on, and the team agrees who writes HANDOFF.md. Say that every change to it then needs what every change
  there needs.
