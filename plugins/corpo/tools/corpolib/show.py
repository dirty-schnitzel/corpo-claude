"""Print the plugin's own text files: a template, a page of its docs, a file that belongs to a skill.

The skills use it instead of opening the file, because the plugin is installed outside the project and Claude Code
asks for permission before it reads a file there; `corpo` itself is a command that the skills are allowed to run.

    corpo show                          lists the files
    corpo show templates/PLAN.md        prints one
    corpo show <file> <file> ...        prints several, each under a line with its name
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = ("templates", "docs", "skills")
KINDS = (".md", ".json")


def files() -> List[str]:
    """Every file that can be shown, as a path from the plugin's folder."""
    return sorted(path.relative_to(ROOT).as_posix() for folder in FOLDERS for path in (ROOT / folder).rglob("*")
                  if path.suffix in KINDS)


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="corpo show", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", metavar="file", help="a path from the list that `corpo show` prints")
    args = ap.parse_args(argv)
    known = files()
    if not args.files:
        print("\n".join(known))
        return 0
    names = [name.replace("\\", "/") for name in args.files]
    for name in names:
        if name not in known:
            print(f"corpo show: the plugin has no file {name!r}; it has:\n  " + "\n  ".join(known), file=sys.stderr)
            return 2
    for number, name in enumerate(names):
        if len(names) > 1:
            print(f"{chr(10) if number else ''}===== {name} =====")
        print((ROOT / name).read_text(encoding="utf-8"), end="")
    return 0
