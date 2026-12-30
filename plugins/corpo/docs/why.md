# Why it is built this way, what it costs, and when not to use it

corpo was not designed on paper. It grew in one project, a program that plays a 2D combat game from the picture on the screen,
which one person builds with Claude Code. **All numbers here are that one project's and that one person's.** They show what went
wrong there and why each piece exists; they do not prove that the same helps you. `corpo stats` prints such numbers for your own
project.

## What went wrong
**One page for everything.** Rules, the present state, instructions and finished work all stood in one HANDOFF.md, and nothing
ever left it. After three weeks of November 2026 (117 sessions) it had 2,578 lines, too many to read at once. 87 of the 117
sessions began with some form of "read the handoff", and at its tenth step a session's conversation held 63,000 tokens (the
median). A **token** is about three quarters of a word, and every step of a session sends the whole conversation again, so what a session
reads at its start is paid for in each of its several hundred steps.

**Plans that nobody could read.** By December one plan had 445,000 characters, and about 351,000 of them were the reports of
steps, most of them closed long ago. No session reads that whole, so a decision that binds a later step sat unread in an old
report. Another plan lay in two branches, with 530 lines in one and 221 in the other, and nothing said which copy was the
living one.

**One person, seven sessions.** On one day four managers and three executors were open at once. No page showed all
of it.

## What answers it
| The problem | The answer |
|---|---|
| One page holds everything | content is filed by how long it stays true: `CLAUDE.md`, `HANDOFF.md`, plans, a history file that is only searched (`files.md`) |
| The page grows again | limits in numbers, checked by `corpo check`, and one rule: it is rewritten, never extended |
| A plan is too long to ask where it stands | the **status block**: the state in fifteen lines at the top, in a fixed shape that programs read |
| What binds is buried in reports | "Decisions in force", one line each, under the block; a closed step's report moves out of the plan, word for word |
| A small question interrupts a big step | the **manager**, a session with a small conversation, answers it. In the executor's session it would be paid for until the step ends |
| Nobody sees the whole | the **director**, started fresh each time. If it cannot say where things stand from the files alone, a block is wrong |
| "It works well" ends a step | **gates**: a number, a limit and the command that prints it, written before the step is built |
| A missed number is explained away | the executor stops with the number and the user decides. A new limit after the fact would hide that the plan's idea was wrong |
| Improving goes in circles | **areas**: each round changes one thing, its bar is written first, and a closed idea is not tried again without something new |

The test of the whole is one sentence: **a fresh session must be able to go on from the files alone.**

## What it did there, and what it did not
Compared with the November numbers, measured with `corpo stats` on 241 sessions from 6 to 30 December 2026:
- Sessions that began by asking for the handoff: 87 of 117 before, **7 of 241** after.
- **The sessions did not get smaller.** The context sent with a step was 216,000 tokens on average before and 288,000 after, and at
  the tenth step it was 122,000 (the median) instead of 63,000. Why was not
  measured.

So do not take this up to save tokens. It is there so that several pieces of work can run side by side, a session can be
closed at any time, and a "done" can be checked. How much that is worth was not put into numbers either.

## What it costs
- **Your attention.** More sessions to open, a plan to read before anything is built, decisions to make. You are the one who
  approves and merges; if you would rather not, this is the wrong tool.
- **Tokens.** Planners measure, managers read along, the director looks at everything. The plugin adds about 1,000 tokens to
  every session in which it is enabled, a role's instructions another 1,300 to 2,400 when it starts, and `HANDOFF.md` up to
  about 4,000 in a project that is set up.
- **Discipline.** A status block that is not kept true is worse than none, because the director believes it. The managers do
  this work, but only while you use them.

## When not to use it
- The work fits one session at a time and you know what to do. Ordinary Claude Code is quicker.
- The project is finished, or touched a few times a year.
- Nothing can be measured or judged at the end of a step. Then a gate is a form to fill in.
- Several people want to share one `HANDOFF.md`. That is not solved in this version (`troubleshooting.md`).
- You want Claude to run for hours without you. Here a session stops at a missed gate and waits for your decision.

`/corpo:init` may also come to the answer "you do not need this", and then writes nothing.

## What was decided against
- **One long session that knows everything.** Each step sends all of it again, and when it is lost, so is the state.
- **Sessions that ask each other for their state.** Waking a manager with a long conversation to ask where it stands costs far
  more than reading fifteen lines from a file. A file also answers when the session is gone.
- **A director that stays open.** It would answer from memory, and nobody would notice that the files had become wrong.
- **Hooks that force the rules.** A hook is a program that Claude Code runs by itself at a fixed moment. The user of
  that project turned down three of them, to be thought about again when a written rule keeps being broken. The plugin has
  one hook, which only offers the setup.
- **A model written into each skill.** Claude Code would use it for one turn only. The model is chosen when the session starts, so
  the skills give you the whole line to type.
- **A big setup for every project.** Roles are switched on when they earn their place (`roles.md`, last section).
- **A report rewritten into a summary.** A closed step's report is moved word for word and carries a checksum, so that nobody
  has to trust a retelling of the numbers.
