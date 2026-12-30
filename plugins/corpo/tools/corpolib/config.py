"""The project's settings: `.claude/corpo.json` with the defaults filled in.

The file is looked for in the current checkout first, then in the main checkout, when git does not hold it there (a
setup that somebody keeps to themselves). Else a checkout that has none (an old branch, a worktree made before the setup
was merged) gets the copy of the shared branch, the branch where finished work of every plan meets. A shared branch of
somebody else's does not count: see `shared_copies`. Where the name of the branch cannot tell whose it is, the settings
hold, and `author` says who wrote them. A broken file never stops a tool: what is wrong is told in plain words, and the
default stands in for it.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
from typing import Dict, List, NamedTuple, Optional

from .gitio import UNSUPPORTED, CannotRun, Git, Ref, as_text, layout, private_copy, top_folder

FILE = ".claude/corpo.json"
DEFAULTS = {
    "version": 1,
    "shared_branch": "dev",
    "main_branch": "main",
    "remote": "origin",
    "push": True,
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
    # The rest is filled only when no file counts, which is when `source` is None:
    unmerged: List[str] = []    # local branches with a file that has not reached the shared branch it names
    colleagues: List[str] = []  # fetched branches with a file: a setup that is probably somebody else's
    rivals: List[str] = []      # two or more branches that could each be the shared one, so that none was used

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


class Copy(NamedTuple):
    """A corpo.json on a branch."""
    ref: Ref
    values: dict
    own: dict
    errors: List[str]


def shown(ref: Ref) -> str:
    return f"{ref.remote}/{ref.branch}" if ref.remote else ref.branch


def shared_copies(git: Git) -> Settings:
    """The settings of a checkout that has no file itself, from the branches.

    The shared branch's name is written in the file we look for, so a copy counts when it lies on the branch that it
    names. (Is that very line broken, a usual name of such a branch does instead.) It must also be this user's branch: a
    local one, or a fetched one whose name says that everybody shares it. In a team each person may have a shared branch of
    their own, and a fetched `<initials>/dev` is most likely a colleague's.
    """
    hits = [Copy(ref, *parse(as_text(data))) for ref, data in on_branches(git)]
    if not hits:
        return Settings(copy.deepcopy(DEFAULTS), None, [], {}, False)
    local, remotes = {ref.branch for ref in git.branches() if not ref.remote}, git.lines("remote")
    named: Dict[str, List[Copy]] = {}
    usual: Dict[str, List[Copy]] = {}
    others: List[Copy] = []
    for hit in hits:
        branch, remote = hit.ref.branch, hit.ref.remote
        foreign = remote and branch not in local and (
            branch not in USUAL_SHARED or (remote != hit.values["remote"] and len(remotes) > 1))
        if not foreign and hit.values["shared_branch"] == branch:
            named.setdefault(branch, []).append(hit)
        elif not foreign and branch in USUAL_SHARED and "shared_branch" not in hit.own:
            usual.setdefault(branch, []).append(hit)
        else:
            others.append(hit)

    newest = []
    for found in (named or usual).values():
        here = next((hit for hit in found if not hit.ref.remote), None)
        there = next((hit for hit in found if hit.ref.remote), None)
        newest.append(here or there if not (here and there) else
                      there if git.newer(here.ref.full, there.ref.full) == there.ref.full else here)
    if len(newest) > 1:                                 # a colleague's `dev` beside one of this user's own
        own = [hit for hit in newest if wrote(git, [ref.full for ref in git.branches() if ref.branch == hit.ref.branch])]
        newest = own if len(own) == 1 else newest
    if newest and all((hit.own, hit.errors) == (newest[0].own, newest[0].errors) for hit in newest):
        ref, values, own, errors = newest[0]
        return Settings(values, f"{FILE} on the branch {shown(ref)} (this checkout has none)", errors, own, False)
    if newest:
        return Settings(copy.deepcopy(DEFAULTS), None, [], {}, False, rivals=[shown(hit.ref) for hit in newest])
    # Every branch made from a colleague's shared branch has their file too: only the shared one is named.
    far = [hit for hit in others if hit.ref.remote]
    far = [hit for hit in far if hit.ref.branch == hit.values["shared_branch"]] or far
    theirs = {hit.ref.branch for hit in far}
    near = [hit for hit in others if not hit.ref.remote and hit.values["shared_branch"] not in theirs]
    mine = {hit.ref.branch for hit in near}
    far = [hit for hit in far if hit.ref.branch not in mine]
    return Settings(copy.deepcopy(DEFAULTS), None, [], {}, False, unmerged=[shown(hit.ref) for hit in near],
                    colleagues=[shown(hit.ref) for hit in far])


def load(folder) -> Settings:
    """The settings that hold in `folder`. Works outside git too: then only the folder itself is looked in."""
    try:
        top, git = top_folder(folder), Git(folder)
    except CannotRun:
        top, git = str(folder), None
    path, here = os.path.join(top, *FILE.split("/")), True
    if not os.path.isfile(path):
        path, here = private_copy(git, FILE) if git else None, False
    if path:
        with open(path, "rb") as f:
            values, own, errors = parse(as_text(f.read()))
        where = "in this checkout" if here else "in the project's main folder, where git does not hold it"
        return Settings(values, f"{FILE} {where}", errors, own, here)
    return shared_copies(git) if git else Settings(copy.deepcopy(DEFAULTS), None, [], {}, False)


# ---- whose setup it is

class Author(NamedTuple):
    yours: Optional[bool]       # None when it cannot be told, or when nothing is committed yet
    names: List[str]            # who else wrote it, the latest first
    note: str                   # what to ask the user about it; "" when there is nothing to ask


def wrote(git: Git, refs: List[str]) -> bool:
    """Whether this user made one of the commits that changed the settings or HANDOFF.md there."""
    email = git.out("config", "user.email")
    return bool(email and refs and git.out("log", "-1", "--format=%H", "--no-mailmap", "--fixed-strings",
                                           "--regexp-ignore-case", f"--author=<{email}>", *refs, "--", FILE, "HANDOFF.md"))


def author(git: Git, s: Settings) -> Author:
    """Whether the user of this computer wrote the setup that holds here. The branch's name does not tell: a clone brings
    a colleague's `dev` along. So the history of the settings and of HANDOFF.md on the shared branch is asked, and this
    folder's own branch as well when its settings are other ones: a setup that is not merged yet."""
    if not s.source:
        return Author(None, [], "")
    shared = [ref.full for ref in git.branches()
              if ref.branch == s.values["shared_branch"] and ref.remote in (None, s.values["remote"])]
    held = git.objects(f"{ref}:{FILE}" for ref in ["HEAD", *shared])
    given = {name: data and parse(as_text(data))[1] for name, data in held.items()}     # the text may differ, by line ends
    mine = given.pop(f"HEAD:{FILE}")
    refs = shared + (["HEAD"] if s.here and mine is not None and mine not in given.values() else [])
    if not refs or wrote(git, refs):
        return Author(True if refs else None, [], "")
    who = {name: git.lines("log", "--format=%an", *refs, "--", name) for name in (FILE, "HANDOFF.md")}
    names = list(dict.fromkeys(who[FILE] + who["HANDOFF.md"]))
    if not names:
        return Author(None, [], "")
    what = "This setup" if who[FILE] else f"HANDOFF.md on the branch {s.values['shared_branch']}"
    by = ", ".join(names[:3]) + (" and others" if len(names) > 3 else "")
    ask = (f"Before anything is committed to the shared branch {s.values['shared_branch']}, ask the user once: work with this "
           "setup and its HANDOFF.md, or make a setup of their own beside it (/corpo:init)?")
    if not git.out("config", "user.email"):
        return Author(None, names, f"{what} was written by {by}. Whether that is this user cannot be told: git knows no "
                      f"address of theirs (git config user.email). {ask}")
    return Author(False, names, f"{what} was written by {by}, not by you (nothing in its history has your git address). {ask}")


def why_not(s: Settings) -> List[str]:
    """What there is although no file counts, one sentence each."""
    lines = [f"the branch {name} has one that has not reached the shared branch" for name in s.unmerged[:5]]
    lines += [f"a colleague may have a setup on the branch {name}: it does not count here, unless you switch to that "
              "branch because it is yours" for name in s.colleagues[:5]]
    if s.rivals:
        lines.append(f"the branches {', '.join(s.rivals)} each have one and call themselves the shared branch, so none "
                     "is used: work in a folder on the right one, or delete the other")
    return lines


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
    git = Git(top_folder(os.getcwd()))
    s, place = load(git.folder), layout(git)
    by = author(git, s)
    if args.json:
        print(json.dumps({"found": s.source is not None, "source": s.source, "errors": s.errors, "yours": by.yours,
                          "written_by": by.names, "main_folder": place.main, "layout_supported": place.supported,
                          "settings": s.values}, ensure_ascii=False, indent=2))
        return 1 if s.errors else 0
    if s.source:
        print(f"From {s.source}:")
    else:
        print(f"This project is not set up: there is no {FILE}. Nobody agreed to these defaults here (/corpo:init sets "
              "it up):")
        for line in why_not(s):
            print(f"  ({line})")
    for key, value, note in rows(s.values, s.own):
        print(f"  {key:<27} {value:<14} {note}".rstrip())
    if place.main:
        print(f"The main folder: {place.main}")
    if not place.supported:
        print(f"UNSUPPORTED: {UNSUPPORTED}.")
    if by.note:
        print(f"WHOSE SETUP: {by.note}")
    if not s["push"]:
        print("NO PUSH: \"push\" is false, so sessions commit and never push, whatever a skill says. Fetching is fine.")
    for error in s.errors:
        print(f"FAULT in {FILE}: {error}")
    if s.errors:
        print("The default stands in for each faulty setting, so a branch or folder above may be the wrong one: change "
              "nothing in this project until the file is corrected.")
    return 1 if s.errors else 0
