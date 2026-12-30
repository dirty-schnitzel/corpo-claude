"""Where a running plan and an area of the project meet: files that the area owns and the plan works on.

Two questions, because each misses something: which files does the plan SAY it works on (its Code line), and which
files does its home branch REALLY change against the shared branch.
"""
from __future__ import annotations

from typing import List, NamedTuple, Optional

from . import globs
from .blocks import is_plan_file
from .project import Copy, Document, Project


class Overlap(NamedTuple):
    plan: Document
    area: Document
    said: List[str]             # files (or paths that do not exist yet) under both the Code line and Owns
    changed: List[str]          # files the plan's home branch changes and the area owns
    known: bool                 # one of the two blocks already names the other


def find(project: Project) -> List[Overlap]:
    plans = [d for d in project.documents() if not d.is_area and d.block and not d.block.finished]
    areas = [d for d in project.documents() if d.is_area and d.block and not d.block.finished and d.block.paths()]
    found = []
    for plan in plans if areas else []:
        files, changed = tracked(plan.best), changed_files(project, plan.best)
        says = plan.block.paths()
        for area in areas:
            owns = area.block.paths()
            said = globs.matching(says, globs.matching(owns, files))
            said += globs.shared_patterns(owns, [path for path in says if not globs.matching([path], files)])
            really = globs.matching(owns, changed)
            if said or really:
                found.append(Overlap(plan, area, said, really, names(plan, area) or names(area, plan)))
    return found


def names(one: Document, other: Document) -> bool:
    """Whether the Touches line of `one` names `other`, by its file or its topic."""
    line = one.block.fields.get("Touches plans" if one.is_area else "Touches other plans", "").lower()
    topic = other.name[5:-3].lower()
    return other.name[:-3].lower() in line or topic in line.replace("`", " ").replace(",", " ").split()


def tracked(copy: Copy) -> List[str]:
    return (copy.git.out("ls-tree", "-r", "--name-only", "-z", copy.ref) or "").split("\0")[:-1]


def changed_files(project: Project, copy: Copy) -> List[str]:
    """What a branch changes against the shared branch since the two parted, with the uncommitted files of its
    folder. Plan and area files themselves are left out: every branch changes its own."""
    changed: List[str] = list(copy.worktree.changed) if copy.worktree else []
    base: Optional[str] = copy.git.out("merge-base", project.shared_ref, copy.ref) if project.shared_ref else None
    if base and copy.branch != project.shared:
        changed += (copy.git.out("diff", "--name-only", "-z", base, copy.ref) or "").split("\0")[:-1]
    return sorted(name for name in set(changed) if not is_plan_file(name))
