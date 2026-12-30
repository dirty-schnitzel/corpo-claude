"""Move a closed step's report out of its plan, word for word.

A plan file holds the plan (the design, the steps, the gates, the prompts: true for the plan's whole life) and the
step reports (needed in full only while their step is open). When a step is closed, its report goes to a file of its
own and the plan keeps one stub line, under which the plan's manager writes the gate's result, the decisions that bind
later steps, and nothing else.

    corpo file-step PLAN-search.md --from "## Step 1 (2026-03-10" --title "Step 1" --dry-run
    corpo file-step PLAN-search.md --from "**2a, the index" --until "**2b, the ranking" --title "Step 2a"
    corpo file-step --verify docs/plans/search/step-1.md

--from / --until: a line number (1-based), or the text a line opens with; it must open exactly one line. --until is
the first line that STAYS. Without it, a range that starts at a heading ends at the next heading of the same or a
higher level ('#' lines inside a code block are not headings); any other start needs --until.
--to: the report's file; without it `<reports>/<topic>/<title>.md` beside the plan, with `reports` (for an area,
`area_logs`) from .claude/corpo.json and the title as a file name.

What it guarantees: the bytes moved are the bytes written (their sha256 is in the report's header and in the stub;
--verify checks it later); every other byte of the plan stays, mixed line endings included; an existing report is never
overwritten; a range that is not exactly one refuses and writes nothing. It works on bytes and never decodes the moved
text. Only a PLAN-*.md or AREA-*.md of this repository's worktrees is read, and the report is a .md file in the same
worktree, outside .git and .claude, because Claude may run this command without a question. Run it on the branch that holds the plan's live copy, while no executor is writing to the plan; start with
--dry-run and read the first and last line it prints, and the line that stays next: when that still belongs to the
report, a heading inside the report has ended the range too early.

Exit codes: 0 moved, or verified; 1 the verified report was changed; 2 refused, nothing was written.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import os
import re
import sys
from pathlib import Path
from typing import List, Optional

from . import config
from .blocks import is_plan_file
from .gitio import Git, folder_key
from .markdown import headings

MARK = b"<!-- moved text below, word for word -->\n"


class FilingError(Exception):
    """The move is refused; nothing was written."""


def _text(line: bytes) -> str:
    return line.decode("utf-8", errors="replace").rstrip("\r\n")


def _find(lines: List[bytes], spec: str, what: str) -> int:
    if spec.isdigit():
        if not 1 <= int(spec) <= len(lines) + 1:
            raise FilingError(f"{what} {spec}: the file has {len(lines)} lines")
        return int(spec) - 1
    key = spec.encode("utf-8")
    hits = [i for i, line in enumerate(lines) if line.startswith(key)] if key else []
    if not hits:
        raise FilingError(f"{what} {spec!r}: no line opens with it")
    if len(hits) > 1:
        raise FilingError(f"{what} {spec!r}: {len(hits)} lines open with it (lines "
                          f"{', '.join(str(i + 1) for i in hits[:8])}) - give more of the line, or its number")
    return hits[0]


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".filing-tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def file_step(plan, start: str, until: Optional[str], target, title: str, *, today: Optional[str] = None,
              dry_run: bool = False) -> dict:
    plan, target = Path(plan), Path(target)
    today = today or datetime.date.today().isoformat()
    try:
        raw = plan.read_bytes()
    except OSError as e:
        raise FilingError(f"{plan} cannot be read: {e.strerror}") from None
    lines = raw.splitlines(keepends=True)
    a = _find(lines, start, "--from")
    if a >= len(lines):
        raise FilingError(f"--from {start}: the file has {len(lines)} lines")
    heads = headings(lines)
    if until is not None:
        b = _find(lines, until, "--until")
    elif a in heads:
        b = next((i for i in sorted(heads) if i > a and heads[i] <= heads[a]), len(lines))
    else:
        raise FilingError("--from is not a heading: name the first line that stays with --until")
    if b <= a:
        raise FilingError(f"--until (line {b + 1}) is not after --from (line {a + 1}): it comes before or at it")
    if target.exists():
        raise FilingError(f"{target} exists: a filed report is never overwritten")

    moved = b"".join(lines[a:b])
    sha = hashlib.sha256(moved).hexdigest()
    eol = "\r\n" if lines[a].endswith(b"\r\n") else "\n"
    try:
        shown = target.resolve().relative_to(plan.resolve().parent).as_posix()
    except ValueError:
        shown = target.name                 # outside the project: an absolute path would mean nothing to others
    note = f"moved word for word to `{shown}` ({b - a} lines, sha256 {sha[:12]})."
    if a in heads:                          # the heading stays where every other file cites it
        head = lines[a] if lines[a].endswith((b"\n", b"\r")) else lines[a] + eol.encode()
        stub = head + f"Filed {today}: {note}{eol}{eol}".encode("utf-8")
    else:
        stub = f"**{title} - filed {today}:** {note}{eol}".encode("utf-8")
    new_plan = b"".join(lines[:a]) + stub + b"".join(lines[b:])
    header = (f"# {plan.stem}: {title}\n\n"
              f"Moved word for word from `{plan.name}` (lines {a + 1}-{b} of it) on {today}. Not edited after "
              f"the move: `corpo file-step --verify` on this file checks it.\n\n"
              f"sha256: {sha}\n"
              f"sha256 with plain line feeds: {hashlib.sha256(plain(moved)).hexdigest()}\n\n").encode("utf-8") + MARK
    result = {"lines": b - a, "bytes": len(moved), "sha256": sha, "from_line": a + 1, "until_line": b + 1,
              "first": _text(lines[a]), "last": _text(lines[b - 1]),
              "stays": _text(lines[b]) if b < len(lines) else "(the end of the file)",
              "partly": until is None and _cut_short(lines, heads, a, b, title),
              "plan_bytes": (len(raw), len(new_plan)), "target": str(target)}
    if dry_run:
        return result
    try:
        _write(target, header + moved)      # the report first: if the plan's write fails, nothing is lost
        if compare(target) != "same":
            raise FilingError(f"{target} does not verify after the write: the plan was left as it was")
        _write(plan, new_plan)
    except OSError as e:
        raise FilingError(f"writing failed ({e.strerror}): {e.filename}; compare the plan and {target} before "
                          "trying again") from None
    return result


def _cut_short(lines: List[bytes], heads: dict, a: int, b: int, title: str) -> bool:
    """Whether the range from the heading at `a` ended at `b` on a heading that still belongs to the same step. It can be
    told when the heading above `a` opens with the title, as `### Step 1: ...` does for "Step 1": it is then the step's."""
    above = next((i for i in sorted(heads, reverse=True) if i < a and heads[i] < heads[a]), None)
    if above is None or b not in heads or heads[b] <= heads[above]:
        return False
    return bool(re.match(re.escape(title.strip()) + r"\b", _text(lines[above]).lstrip("#").strip(), re.I))


def check_place(plan, target=None) -> None:
    """Refuses a source that is no plan or area of this repository, and a target that is no page beside it."""
    if not is_plan_file(Path(os.path.realpath(plan)).name):
        raise FilingError(f"{plan} is not named PLAN-<topic>.md or AREA-<topic>.md: only the report of a plan or an area "
                          "is moved")
    tops = {}
    for line in Git(os.getcwd()).lines("worktree", "list", "--porcelain"):
        if line.startswith("worktree "):
            tops[Path(folder_key(line[len("worktree "):]))] = line

    def home(path):
        """The innermost worktree that holds the path: worktrees lie inside the main checkout."""
        parents = Path(folder_key(path)).parents
        return next((parent for parent in parents if parent in tops), None)
    top = home(plan)
    if not top:
        raise FilingError(f"{plan} is in no worktree of this repository")
    if target is None:
        return
    inside = Path(folder_key(target))
    if (inside.suffix.lower() != ".md" or home(target) != top
            or inside.relative_to(top).parts[0].lower() in (".git", ".claude")):
        raise FilingError(f"{target}: the report must be a .md file in the worktree of {Path(plan).name}, outside .git and "
                          ".claude")


def plain(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def compare(target) -> str:
    """"same" when the moved text still has the sha256 its header names, "endings" when only line endings differ (git
    changes them in a checkout with core.autocrlf), else "changed"."""
    data = Path(target).read_bytes()
    m = re.search(re.escape(MARK.rstrip(b"\n")) + rb"\r?\n", data)
    if not m:
        return "changed"
    head, body = data[:m.start()], data[m.end():]
    hashes = dict(re.findall(rb"^(sha256(?: with plain line feeds)?): ([0-9a-f]{64})\s*$", head, re.M))
    if hashes.get(b"sha256", b"").decode() == hashlib.sha256(body).hexdigest():
        return "same"
    same_text = hashes.get(b"sha256 with plain line feeds", b"").decode() == hashlib.sha256(plain(body)).hexdigest()
    return "endings" if same_text else "changed"


def verify(target) -> bool:
    """True when the report's text is the text that was moved."""
    return compare(target) != "changed"


def slug(title: str) -> str:
    """The title as a file name: lower case, every run of other characters one hyphen."""
    return re.sub(r"[\W_]+", "-", title.lower()).strip("-")


def default_target(plan, title: str) -> Path:
    """<reports>/<topic>/<title>.md beside the plan; an area's log goes under area_logs."""
    plan = Path(plan)
    m = re.match(r"(PLAN|AREA)-(.+)\Z", plan.stem)
    if not m or not slug(title):
        raise FilingError("name the report's file with --to: no default can be made from "
                          + (f"the file name {plan.name}" if not m else f"the title {title!r}"))
    settings = config.load(plan.resolve().parent)
    folder = settings["area_logs" if m.group(1) == "AREA" else "reports"]
    if settings.errors:
        raise FilingError(f"{config.FILE} has a fault ({settings.errors[0]}): correct it, or name the file with --to")
    return plan.parent / folder / m.group(2) / (slug(title) + ".md")


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="corpo file-step", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan", nargs="?", help="the plan or area file")
    ap.add_argument("--from", dest="start", metavar="LINE", help="the first line to move")
    ap.add_argument("--until", metavar="LINE", help="the first line that stays")
    ap.add_argument("--to", metavar="FILE", help="the report's file")
    ap.add_argument("--title", help="what the report is called, such as \"Step 1\"")
    ap.add_argument("--dry-run", action="store_true", help="say what would be moved, and write nothing")
    ap.add_argument("--verify", metavar="REPORT", help="check that a filed report is as it was moved")
    args = ap.parse_args(argv)
    if args.verify:
        try:
            verdict = compare(args.verify)
        except OSError as e:
            print(f"refused: {args.verify} cannot be read: {e.strerror}", file=sys.stderr)
            return 2
        print(f"{args.verify}: " + {"same": "word for word, as moved",
                                    "endings": "word for word, as moved (git changed the line endings)",
                                    "changed": "CHANGED since the move (or no header)"}[verdict])
        return 1 if verdict == "changed" else 0
    if not (args.plan and args.start and args.title):
        ap.error("a move needs the plan, --from and --title")
    try:
        check_place(args.plan)
        target = args.to or default_target(args.plan, args.title)
        check_place(args.plan, target)
        r = file_step(args.plan, args.start, args.until, target, args.title, dry_run=args.dry_run)
    except FilingError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(f"{'WOULD MOVE' if args.dry_run else 'moved'} lines {r['from_line']}-{r['until_line'] - 1} "
          f"({r['lines']} lines, {r['bytes']:,} bytes, sha256 {r['sha256'][:12]}) -> {r['target']}")
    print(f"  first moved: {r['first'][:110]}")
    print(f"  last moved:  {r['last'][:110]}")
    print(f"  stays next:  {r['stays'][:110]}")
    if r["partly"]:
        print("  WARNING: what stays next is a heading of the same step, so the report is "
              f"{'only partly moved' if not args.dry_run else 'longer than what would be moved'}. Name the first line "
              "that stays with --until" + (", or make the headings inside the report bold text." if args.dry_run else "."))
    print(f"  the plan: {r['plan_bytes'][0]:,} -> {r['plan_bytes'][1]:,} bytes")
    return 0
