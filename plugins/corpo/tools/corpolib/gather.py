"""Everything the director reads: git's facts about every worktree and the status block of every plan and area.

It changes nothing but the fetched copies of the remote's branches. A block is printed from its home, the branch
that its own Home line names. A copy elsewhere that differs gets one line, which says whether it is older; the copies that
are the same share a line.
"""
from __future__ import annotations

import argparse
import datetime
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import List

from . import overlap
from .blocks import looks_finished
from .config import why_not
from .gitio import UNSUPPORTED, read_text
from .project import Copy, Document, Project, Worktree

SHOW_FINISHED_DAYS = 14         # a plan that is DONE is printed whole this long, then in one line


def when(stamp) -> str:
    return datetime.datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M")


def some(names: List[str], most: int = 5) -> str:
    more = f" and {len(names) - most} more" if len(names) > most else ""
    return ", ".join(f"`{name}`" for name in names[:most]) + more


def count(number, one: str, many: str = "") -> str:
    return f"{number:,} {one if number == 1 else many or one + 's'}"


def top_lines(p: Project) -> List[str]:
    lines = [f"Gathered {datetime.datetime.now():%Y-%m-%d %H:%M} in `{p.top}`."]
    if p.fetch_failed:
        lines.append(f"WARNING: `git fetch {p.remote}` failed: what is said about {p.remote} may be old.")
    if not p.has_remote:
        others = p.git.lines("remote")
        lines.append(f"There is no remote named `{p.remote}`" + (f" (there is {some(others)})" if others else "")
                     + ": only this computer's branches are compared.")
    if not p.settings.source:
        lines.append("This project is not set up for corpo (no .claude/corpo.json): the default settings are used, and "
                     "nobody agreed to them here.")
        lines += [line[0].upper() + line[1:] + "." for line in why_not(p.settings)]
    if not p.layout.supported:
        lines.append(f"WARNING: {UNSUPPORTED}.")
    if p.author.note:
        lines.append(f"WHOSE SETUP: {p.author.note}")
    if not p.settings["push"]:
        lines.append('"push" is false: this project\'s sessions commit and never push.')
    lines += [f"WARNING: .claude/corpo.json: {error}." for error in p.settings.errors]
    if p.settings.errors:
        lines.append("Until that file is corrected a branch or folder named below may be the wrong one: change nothing.")
    if p.shared_ref:
        ahead, behind = p.shared_counts()
        lines.append(f"The shared branch is `{p.shared}`, compared with as `{p.shared_label}`."
                     + (f" Here it is {count(ahead, 'commit')} ahead, not pushed" + (
                         f", and {behind} behind" if behind else "") + "." if ahead else ""))
    else:
        lines.append(f"The shared branch `{p.shared}` does not exist: nothing can be compared with it.")
    return lines + [handoff_line(p)]


def handoff_line(p: Project) -> str:
    (branch, text), limits = p.shared_copy("HANDOFF.md"), p.settings["limits"]
    here = os.path.join(p.top, "HANDOFF.md")
    mine = read_text(here) if os.path.isfile(here) else None
    if text is None:
        return f"HANDOFF.md: there is none on `{branch}`" + (
            ", but this folder has one." if mine is not None else ".")
    size, lines = len(text), len(text.splitlines())
    over = " OVER THE LIMIT" if lines > limits["handoff_lines"] or size > limits["handoff_chars"] else ""
    stamp = p.git.number("log", "-1", "--format=%ct", branch, "--", "HANDOFF.md")
    state = ("this folder has the same copy" if mine == text else
             "THIS FOLDER HAS NO COPY" if mine is None else
             f"THIS FOLDER'S COPY DIFFERS: read `git show {branch}:HANDOFF.md`")
    return (f"HANDOFF.md on `{branch}`: {count(lines, 'line')} (limit {limits['handoff_lines']:,}), "
            f"{count(size, 'character')} (limit {limits['handoff_chars']:,}){over}, last changed "
            f"{when(stamp) if stamp else 'never committed'}; {state}.")


def worktree_lines(p: Project, w: Worktree) -> List[str]:
    lines = ["", f"### `{w.label}` in `{w.folder}`" + (" (the main checkout)" if w.main else "")
             + (" (you are here)" if w is p.here else "")]
    if not w.exists:
        return lines + ["The folder is gone: `git worktree prune` removes its entry."]
    if not w.head:
        return lines + [f"uncommitted files: {len(w.changed)} | no commit yet"]
    facts = [f"uncommitted files: {len(w.changed)}", unpushed(p, w)]
    if p.shared_ref:
        counts = (w.git.out("rev-list", "--left-right", "--count", f"HEAD...{p.shared_ref}") or "? ?").split()
        facts.append(f"against {p.shared_label}: {counts[0]} ahead, {counts[1]} behind")
    last = (w.git.out("log", "-1", "--format=%h %ct %s") or "").split(" ", 2)
    return lines + [" | ".join(facts), f"last commit: {last[0]} {when(int(last[1]))} {last[2][:100]}"]


def unpushed(p: Project, w: Worktree) -> str:
    if not p.has_remote:
        return "unpushed commits: no remote"
    if not p.settings["push"]:
        return "unpushed commits: not counted, nothing is pushed here"
    remote_copy = f"refs/remotes/{p.remote}/{w.branch}"
    if w.branch and remote_copy in p.by_full:
        counts = (w.git.out("rev-list", "--left-right", "--count", f"HEAD...{remote_copy}") or "? ?").split()
        waiting = f", {counts[1]} on {p.remote} not pulled" if counts[1] != "0" else ""
        return f"unpushed commits: {counts[0]}{waiting}"
    alone = w.git.number("rev-list", "--count", "HEAD", "--not", f"--remotes={p.remote}")
    if not w.branch:
        return f"unpushed commits: {alone}"
    return f"unpushed commits: {alone} (the branch is not on {p.remote})"


def document_lines(p: Project, d: Document, everything: bool) -> List[str]:
    best, block = d.best, d.block
    if block.finished and not (everything or d.homeless or best.edited):
        change = best.last_change()
        if change and time.time() - change.time > SHOW_FINISHED_DAYS * 86400:
            return ["", f"### {d.name}: {block.state}, last changed {when(change.time)}; "
                        "block not shown (`--all` shows it)"]
    note = ""
    if d.homeless:
        note = f"  (HOME NOT FOUND: {d.homeless}; this is " + ("the only copy" if not d.others else "the newest copy") + ")"
    limit, size = p.settings["limits"]["status_block_chars"], len(block.text)
    change = best.last_change()
    since = best.git.number("rev-list", "--count", f"{change.sha}..{best.ref}") if change else None
    facts = [f"read from {best.place}",
             f"the block: {size:,} characters, limit {limit:,}" + (" OVER THE LIMIT" if size > limit else ""),
             f"the file: {len(best.text):,} characters",
             f"last committed {when(change.time)}" if change else "never committed",
             f"commits on that branch since then: {since}" if since is not None else "",
             f"uncommitted edits: {'YES' if best.edited else 'no'}" if best.worktree else ""]
    lines = ["", f"### {d.name}{note}", "(" + " | ".join(f for f in facts if f) + ")"]
    lines += [f"The block does not have the agreed shape: {fault}." for fault in block.faults]
    same = [copy for copy in d.others if copy.text == best.text and not copy.edited]
    lines += [block.text] + [copy_line(d, copy) for copy in d.others if copy not in same]
    if same:
        lines.append("- the same copy in " + ", ".join(copy.place for copy in same))
    return lines


def copy_line(d: Document, copy: Copy) -> str:
    """What another copy of the same file is worth."""
    line = f"- another copy in {copy.place}: "
    edited = ", with uncommitted edits" if copy.edited else ""
    if copy.text == d.best.text:
        return line + "the same text" + edited
    older = copy.age()[:2] < d.best.age()[:2]
    says = ""
    if copy.block and copy.block.text != d.block.text:
        says = f" (its block says: updated {copy.block.fields.get('Updated', '?')}, home `{copy.block.home}`)"
    elif not copy.block:
        says = " (it has no status block)"
    verdict = "OLDER, do not read it" if older else "DIFFERS and is not older: somebody edits the plan away from its home"
    return line + verdict + edited + says


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="corpo gather", description="Print the state of every worktree, plan and area.")
    ap.add_argument("--no-fetch", action="store_true", help="do not ask the remote for news first")
    ap.add_argument("--all", action="store_true", help=f"also print the blocks of plans and areas that were finished "
                    f"more than {SHOW_FINISHED_DAYS} days ago")
    args = ap.parse_args(argv)
    p = Project(os.getcwd(), fetch=not args.no_fetch)
    documents = p.documents()
    with ThreadPoolExecutor(8) as pool:                 # git answers slowly on some systems, so ask side by side
        trees = list(pool.map(lambda w: worktree_lines(p, w), p.worktrees))
        shown = list(pool.map(lambda d: document_lines(p, d, args.all), [d for d in documents if d.block]))

    print("\n".join(top_lines(p)))
    print("\n## Worktrees")
    print("\n".join(line for lines in trees for line in lines) or "none")
    print("\n## Plans and areas, each from its home")
    print("\n".join(line for lines in shown for line in lines) or "\nnone")

    print("\n## Plan and area files without a status block")
    bare = [d for d in documents if not d.block]
    for d in bare:
        print(f"- {d.name} in {d.best.place}" + (": says at its top that it is finished" if
                                                 looks_finished(d.best.text) else ": NOT marked as finished"))
    if not bare:
        print("none")

    print("\n## Areas and plans: files that an area owns and a running plan works on")
    meets = overlap.find(p)
    for o in meets:
        print(f"- {o.plan.name} and {o.area.name}" + (" (one of the two blocks already names the other)"
                                                     if o.known else " (NEITHER BLOCK NAMES THE OTHER)"))
        if o.said:
            print(f"  - the plan's Code line: {count(len(o.said), 'file or path', 'files or paths')}: {some(o.said)}")
        if o.changed:
            print(f"  - changed on {o.plan.best.place}: {count(len(o.changed), 'file')}: {some(o.changed)}")
    if not meets:
        print("none")
    return 0
