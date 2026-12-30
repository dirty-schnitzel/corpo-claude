# Changelog

## 0.1.0 - 2026-12-30
The first version.
- **Roles as commands:** `/corpo:planner`, `/corpo:manager` (for a plan or an area), `/corpo:executor`, `/corpo:director`,
  `/corpo:handoff`.
- **`/corpo:init`:** studies a project, asks, proposes a setup that fits, and writes it on a branch of its own after a yes. At the
  start of a session in a project that is not set up, a hook offers it, at most once a day.
- **Your git stays yours:** nothing is committed in a project that is not set up without asking, your unpushed commits and the files
  that you keep out of git are left alone, and a colleague's setup in the same repository does not count as yours.
- **`/corpo:help`:** where the project stands, which command fits, and answers from the documentation.
- **The `corpo` command,** which the skills use: `gather`, `check`, `file-step`, `stats`, `survey`, `show`, `config`, `hook`. Python 3.9,
  standard library only.
- **Three helper agents** for side questions: `corpo:opus-helper`, `corpo:sonnet-helper`, `corpo:run-analyst`.
- **Documentation** with a filled-in example. The format of `.claude/corpo.json` is version 1.

Known limits: several people sharing one `HANDOFF.md` is not solved; it has not been run on macOS or Linux yet.
