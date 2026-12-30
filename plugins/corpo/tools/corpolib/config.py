"""The project's settings: `.claude/corpo.json` with the defaults filled in.

The file is looked for in the current checkout first. A checkout that has none (an old branch, a worktree made
before the setup was merged) gets the copy of the shared branch, the branch where finished work of every plan
meets. A broken file never stops a tool: what is wrong is told in plain words, and the default stands in for it.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
from typing import List, NamedTuple, Optional

from .gitio import CannotRun, Git, as_text, top_folder

FILE = ".claude/corpo.json"
DEFAULTS = {
    "version": 1,
    "shared_branch": "dev",
    "main_branch": "main",
    "remote": "origin",
    "worktrees": True,
    "reports": "docs/plans",
    "area_logs": "docs/areas",
    "prompts": "docs/prompts",
    "history": "HISTORY.md",
    "limits": {"handoff_lines": 150, "handoff_chars": 15000, "claude_md_lines": 200, "status_block_chars": 2000,
               "handoff_row_chars": 300},
    "roles": {
        "planner": {"use": True, "model": "opus", "effort": "xhigh"},
        "manager": {"use": True, "model": "opus", "effort": "high"},
        "executor": {"use": True, "model": "opus", "effort": "high"},
        "director": {"use": True, "model": "opus", "effort": "high"},
    },
}
EFFORTS = ("low", "medium", "high", "xhigh", "max")
PATHS = ("reports", "area_logs", "prompts", "history")
BRANCHES = ("shared_branch", "main_branch", "remote")
USUAL_SHARED = ("dev", "develop", "main", "master", "trunk")


class Settings(NamedTuple):
    values: dict                # every key of DEFAULTS, always complete
    source: Optional[str]       # where the file was found, None when the project is not set up
    errors: List[str]           # what is wrong with the file, one plain sentence each
    own: dict                   # the valid part of the file itself
    here: bool                  # the file is in this checkout, not read from another branch
    elsewhere: List[str]        # branches that have a file although the shared branch has none

    def __getitem__(self, key):
        return self.values[key]


def kind(value) -> str:
    for types, name in ((bool, "true/false"), ((int, float), "a number"), (str, "a text"), (dict, "an object"),
                        (list, "a list")):
        if isinstance(value, types):
            return name
    return "null"


def fault(key: str, value, default) -> Optional[str]:
    """Why `value` cannot be the setting `key`, or None."""
    if kind(value) != kind(default) or isinstance(value, float):
        want = "a whole number" if kind(default) == "a number" else kind(default)
        return f'"{key}" must be {want}, not {kind(value)} ({json.dumps(value, ensure_ascii=False)[:60]})'
    if key == "version" and value != 1:
        return f'"version" is {value}, and this version of the plugin knows only version 1'
    if kind(default) == "a number" and value < 1:
        return f'"{key}" must be 1 or more, not {value}'
    if key.endswith(".effort") and value not in EFFORTS:
        return f'"{key}" is "{value}"; it must be one of {", ".join(EFFORTS)}'
    if kind(default) == "a text":
        if not value.strip():
            return f'"{key}" is empty'
        if key in BRANCHES and (value != value.strip() or " " in value):
            return f'"{key}" is "{value}", and a git name has no spaces'
        if key in PATHS:
            parts = value.replace("\\", "/").split("/")
            if parts[0] == "" or ":" in parts[0] or ".." in parts:
                return f'"{key}" is "{value}"; it must be a path inside the project, such as "{default}"'
    return None


def merge(given: dict, defaults: dict, errors: List[str], before: str = ""):
    """(the defaults with the valid part of `given` over them, that valid part). Faults are added to `errors`."""
    full, own = copy.deepcopy(defaults), {}
    for key, value in given.items():
        name = before + key
        if key not in defaults:
            errors.append(f'"{name}" is not a setting; the known ones here are {", ".join(defaults)}')
            continue
        wrong = fault(name, value, defaults[key])
        if wrong:
            errors.append(wrong)
        elif isinstance(value, dict):
            full[key], own[key] = merge(value, defaults[key], errors, name + ".")
        else:
            full[key] = own[key] = value.replace("\\", "/").rstrip("/") if name in PATHS else value
    return full, own


def parse(text: str):
    """(all settings, the file's own, what is wrong) from the text of a corpo.json."""
    try:
        given = json.loads(text)
    except ValueError as e:
        where = f" at line {e.lineno}, column {e.colno}" if isinstance(e, json.JSONDecodeError) else ""
        reason = e.msg if isinstance(e, json.JSONDecodeError) else str(e)
        return copy.deepcopy(DEFAULTS), {}, [f"the file is not valid JSON{where}: {reason}"]
    if not isinstance(given, dict):
        return copy.deepcopy(DEFAULTS), {}, [f"the file must hold an object {{...}}, not {kind(given)}"]
    errors: List[str] = []
    full, own = merge(given, DEFAULTS, errors)
    return full, own, errors


def on_branches(git: Git):
    """[(ref, content)] of every branch, local or fetched, that has a corpo.json. Two git processes in all."""
    refs = git.branches()
    held = git.objects(f"{ref.full}:{FILE}" for ref in refs)
    return [(ref, held[f"{ref.full}:{FILE}"]) for ref in refs if held[f"{ref.full}:{FILE}"] is not None]


def load(folder) -> Settings:
    """The settings that hold in `folder`. Works outside git too: then only the folder itself is looked in."""
    try:
        top, git = top_folder(folder), Git(folder)
    except CannotRun:
        top, git = str(folder), None
    path = os.path.join(top, *FILE.split("/"))
    if os.path.isfile(path):
        with open(path, "rb") as f:
            values, own, errors = parse(as_text(f.read()))
        return Settings(values, f"{FILE} in this checkout", errors, own, True, [])
    hits = on_branches(git) if git else []
    # The shared branch's name is written in the file we look for: a copy counts when it lies on the branch that it
    # names itself. A copy with a fault in that very line can only be recognised by a usual name of such a branch.
    ranked = []
    for ref, data in hits:
        values, own, errors = parse(as_text(data))
        names_itself = values["shared_branch"] == ref.branch and "shared_branch" in own
        usual = USUAL_SHARED.index(ref.branch) if ref.branch in USUAL_SHARED else None
        if names_itself or (usual is not None and "shared_branch" not in own):
            ranked.append((not names_itself, usual if usual is not None else 99, ref.remote is None,
                           ref, values, own, errors))
    if ranked:
        _, _, _, ref, values, own, errors = min(ranked, key=lambda r: r[:3])
        shown = f"{ref.remote}/{ref.branch}" if ref.remote else ref.branch
        return Settings(values, f"{FILE} on the branch {shown} (this checkout has none)", errors, own, False, [])
    return Settings(copy.deepcopy(DEFAULTS), None, [], {}, False, list(dict.fromkeys(r.branch for r, _ in hits)))


def rows(values: dict, own: dict, before: str = ""):
    for key, value in values.items():
        if isinstance(value, dict):
            yield from rows(value, own.get(key, {}), before + key + ".")
        else:
            yield before + key, json.dumps(value, ensure_ascii=False), "" if key in own else "(default)"


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="corpo config", description="Print the project's settings: .claude/corpo.json "
                                 "with the defaults filled in. Exit code 1 when the file has a fault.")
    ap.add_argument("--json", action="store_true", help="print them as JSON: found, source, errors, settings")
    args = ap.parse_args(argv)
    top_folder(os.getcwd())
    s = load(os.getcwd())
    if args.json:
        print(json.dumps({"found": s.source is not None, "source": s.source, "errors": s.errors,
                          "settings": s.values}, ensure_ascii=False, indent=2))
        return 1 if s.errors else 0
    if s.source:
        print(f"From {s.source}:")
    else:
        print(f"This project is not set up: there is no {FILE}. These are the defaults (/corpo:init sets it up):")
        for branch in s.elsewhere:
            print(f"  (the branch {branch} has one that has not reached the shared branch)")
    for key, value, note in rows(s.values, s.own):
        print(f"  {key:<27} {value:<14} {note}".rstrip())
    for error in s.errors:
        print(f"FAULT in {FILE}: {error}")
    if s.errors:
        print("The default is used in place of each faulty setting.")
    return 1 if s.errors else 0
