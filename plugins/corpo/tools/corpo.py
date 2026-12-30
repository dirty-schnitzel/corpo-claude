"""The corpo command: small tools that the corpo skills and hook run. `corpo --help` lists them.

Exit codes, the same for every command:
  0  it ran (a question like `corpo check` answers 0 whether or not it found faults)
  1  it ran and the answer is "not in order": `corpo config` with a broken file, `corpo file-step --verify` with a
     report that was changed
  2  it did not run: wrong arguments, a refused move, not in a git repository, git missing
  3  no Python 3.9 or newer (said by bin/corpo, before this file is reached)
"""
import importlib
import os
import sys

COMMANDS = {            # name: (module in corpolib, one line for --help)
    "survey": ("survey", "the facts that decide a setup: size, people, pace, busy folders, branches, files for agents"),
    "gather": ("gather", "print the state of every worktree, plan and area, read from git and the status blocks"),
    "check": ("check", "look for known faults in the project's setup and say how to fix each"),
    "file-step": ("file_step", "move a closed step's report out of its plan, word for word"),
    "stats": ("stats", "how this project's Claude Code sessions use their context, as totals only"),
    "show": ("show", "print the plugin's own files: a template, a page of its docs, a part of a skill"),
    "config": ("config", "print the project's settings: .claude/corpo.json with the defaults filled in"),
    "hook": ("hook", "the offer to set a project up: session-start | never | reset | status"),
}


def usage():
    width = max(map(len, COMMANDS))
    lines = ["usage: corpo <command> [options]", ""]
    lines += [f"  {name:<{width}}  {text}" for name, (_, text) in COMMANDS.items()]
    return "\n".join(lines + ["", "`corpo <command> --help` explains one command."])


def use_utf8():
    """UTF-8 and plain line feeds on both streams, whatever the console's code page is."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace", newline="\n")
        except (AttributeError, ValueError):
            pass


def main(argv):
    use_utf8()
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(usage())
        return 0
    if argv[0] not in COMMANDS:
        print(f"corpo: there is no command {argv[0]!r}\n\n{usage()}", file=sys.stderr)
        return 2
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from corpolib.gitio import CannotRun
    module = importlib.import_module("corpolib." + COMMANDS[argv[0]][0])
    try:
        code = module.main(argv[1:])
        sys.stdout.flush()
        return code
    except CannotRun as problem:
        print(f"corpo {argv[0]}: {problem}", file=sys.stderr)
        return 2
    except BrokenPipeError:                      # the reader, such as `head`, has seen enough
        sys.stdout = open(os.devnull, "w")
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
