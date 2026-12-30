"""Paths and globs as status blocks write them: `src/api`, `src/**/*.py`, `docs/plan?.md`.

A pattern starts at the project's top folder. `*` and `?` stay inside one folder, `**` crosses folders, and a
pattern that names a folder covers everything under it.
"""
from __future__ import annotations

import re
from typing import Iterable, List

WILD = re.compile(r"[*?\[]")


def clean(pattern: str) -> str:
    pattern = pattern.strip().replace("\\", "/")
    while pattern.startswith("./"):
        pattern = pattern[2:]
    return pattern.strip("/")


def compiled(pattern: str):
    """The pattern as a regular expression over a whole path with forward slashes."""
    p, out, i = clean(pattern), "", 0
    if p in ("", "."):
        return re.compile(r".*\Z", re.S)
    while i < len(p):
        if p.startswith("**/", i) and (i == 0 or p[i - 1] == "/"):
            out, i = out + r"(?:.*/)?", i + 3
        elif p.startswith("**", i):
            out, i = out + ".*", i + 2
        elif p[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif p[i] == "?":
            out, i = out + "[^/]", i + 1
        elif p[i] == "[" and p.find("]", i + 2) > 0:
            end = p.find("]", i + 2)
            inside = p[i + 1:end].replace("\\", "\\\\").replace("[", "\\[")
            out, i = out + "[" + ("^" + inside[1:] if inside[0] in "!^" else inside) + "]", end + 1
        else:
            out, i = out + re.escape(p[i]), i + 1
    try:
        return re.compile(out + r"(?:/.*)?\Z", re.S)
    except re.error:                             # such as a reversed range, [z-a]: take the text as it stands
        return re.compile(re.escape(p) + r"(?:/.*)?\Z", re.S)


def matching(patterns: Iterable[str], paths: Iterable[str]) -> List[str]:
    """The paths that at least one of the patterns covers."""
    tests = [compiled(p) for p in patterns]
    return [path for path in paths if any(t.match(path) for t in tests)]


def shared_patterns(a: Iterable[str], b: Iterable[str]) -> List[str]:
    """Where two lists of patterns meet by their text alone, for files that do not exist yet: the narrower of two
    patterns when the other covers it."""
    b, found = list(b), []
    for one in a:
        for two in b:
            if compiled(one).match(clean(two)):
                found.append(clean(two) or ".")
            elif compiled(two).match(clean(one)):
                found.append(clean(one) or ".")
    return list(dict.fromkeys(found))
