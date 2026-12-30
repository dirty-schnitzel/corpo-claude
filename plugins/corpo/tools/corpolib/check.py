"""Known faults in a project's setup: each with a stable code, what is wrong, the fix, and which session makes it.

It changes nothing. The codes, for the skills that call this:

  not-set-up             there is no .claude/corpo.json
  layout-unsupported     git's own data lies apart from the project's folder, so not every worktree can tell the main folder
  setup-of-another       (a note, not a fault) no commit with this user's git address changed the settings or HANDOFF.md
  config-broken          .claude/corpo.json has a fault; the default is used in place of each faulty setting
  remote-missing         there is no remote of the name that corpo.json gives, and there is one of another name
  shared-branch-missing  the branch that corpo.json calls shared exists neither here nor on the remote
  main-branch-missing    the same for the branch that corpo.json calls the main one
  section-missing        CLAUDE.md lacks the section between <!-- corpo:start --> and <!-- corpo:end -->, or does not
                         import @HANDOFF.md
  claude-md-over-limit   CLAUDE.md has more lines than `limits.claude_md_lines`
  handoff-missing        there is no HANDOFF.md
  handoff-over-limit     HANDOFF.md has more lines or characters than its limits
  handoff-row-over-limit a line of HANDOFF.md that tells a plan's or an area's state is over `limits.handoff_row_chars`
  no-block               a plan or area file without a status block that does not say at its top that it is finished
  block-malformed        a status block without the agreed shape: a missing field, an unknown state, no closing line
  block-over-limit       a status block over `limits.status_block_chars`
  home-missing           the Home line names a branch that does not exist or does not hold the file (not said of what a
                         setup wrote for the shared branch, as long as the setup is not merged)
  stale-block            a status block older than the work under it (the rule is at `stale` below)
  shared-folder          with `worktrees` on: a session that runs in the main checkout or in no worktree's folder, or
                         two of them that name the same folder
  area-overlap           (a note, not a fault) a running plan works on files that an area owns, and neither of the two
                         blocks names the other

Finished plans (DONE) and areas (RETIRED) are left alone: nobody works by them any more, and their branch may be gone.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
from typing import List, NamedTuple, Optional

from . import globs, overlap
from .blocks import TICKED, is_plan_file, looks_finished
from .config import FILE, why_not
from .gather import count, some, when
from .gitio import UNSUPPORTED, folder_key, private_copy, read_text
from .markdown import fenced
from .project import Document, Project

STALE_COMMITS = 3
STALE_HOURS_IDLE = 1            # the block says that nobody runs
STALE_HOURS_RUNNING = 24        # the block names a running session, which commits as it goes
START = re.compile(r"<!--\s*corpo:start\b.*?-->", re.S)
END = re.compile(r"<!--\s*corpo:end\b.*?-->", re.S)
IMPORT = re.compile(r"(?:^|\s)@(?:\.{0,2}/)*HANDOFF\.md\b")
SETUP = "a new session: /corpo:init"
DIRECTOR = "the director: /corpo:director"


class Fault(NamedTuple):
    code: str
    severity: str               # "fault" or "note"
    subject: str                # the file or branch it is about
    message: str
    fix: str
    who: str                    # the session that makes the fix, with the command that starts it


def manager(d: Document) -> str:
    return f"the {'area' if d.is_area else 'plan'}'s manager: /corpo:manager {d.name}"


# ---- the setup: corpo.json, CLAUDE.md, HANDOFF.md

def setup_faults(p: Project) -> List[Fault]:
    s, out = p.settings, []
    if not p.layout.supported:
        out.append(Fault("layout-unsupported", "fault", "the repository", UNSUPPORTED[0].upper() + UNSUPPORTED[1:] + ".",
                         "Work in a plain clone, or without corpo.", "you"))
    if not s.source:
        fix = ("Merge that branch into the shared branch." if s.unmerged else
               "Work in a folder on the branch that is yours." if s.rivals else
               "Ask whose setup that is; the setup session makes one of your own beside it." if s.colleagues else
               "Set the project up.")
        return out + [Fault("not-set-up", "fault", FILE, " ".join(
            [f"This project is not set up for corpo: there is no {FILE}.", *(f"({line})" for line in why_not(s))]),
            fix, SETUP)]
    if p.author.note:
        out.append(Fault("setup-of-another", "note", FILE, p.author.note, "Answer when a session asks. The first commit to "
                         "that branch after a yes ends this note.", "you; for a setup of your own " + SETUP))
    for error in s.errors:
        out.append(Fault("config-broken", "fault", FILE, f"{s.source}: {error}.",
                         "Correct that setting; until then its default is used.", SETUP))
    remotes, known = p.git.lines("remote"), {ref.branch for ref in p.refs}
    if remotes and not p.has_remote:
        known = {ref.branch for ref in p.git.branches()}
        out.append(Fault("remote-missing", "fault", p.remote, f"There is no remote `{p.remote}`, but {some(remotes)}: "
                         "nothing is fetched from there or compared with it.",
                         f'Correct "remote" in {FILE}, or rename the remote.', SETUP))
    if p.settings["main_branch"] not in known | {p.shared}:
        out.append(Fault("main-branch-missing", "fault", p.settings["main_branch"], "The main branch "
                         f"`{p.settings['main_branch']}` exists neither here nor on `{p.remote}`.",
                         f'Correct "main_branch" in {FILE}.', SETUP))
    if p.shared not in known:
        out.append(Fault("shared-branch-missing", "fault", p.shared,
                         f"The shared branch `{p.shared}` exists neither here nor on `{p.remote}`.",
                         f'Create the branch, or correct "shared_branch" in {FILE}.', SETUP))
    return out + claude_md_faults(p) + handoff_faults(p)


def project_text(p: Project, name: str):
    """(text, where it was read) of a file every session shares: from this folder when the project is set up in it,
    because the change may not be committed yet, else from the shared branch, else the main checkout's private one, which
    Claude Code also loads in the worktrees below it."""
    path = os.path.join(p.top, *name.split("/"))
    if p.settings.here and os.path.isfile(path):
        return read_text(path), "in this folder"
    branch, text = p.shared_copy(name)
    private = private_copy(p.git, name) if text is None else None
    return (read_text(private), "in the main folder, where git does not hold it,") if private else (text, f"on `{branch}`")


def claude_md_faults(p: Project) -> List[Fault]:
    found = [(name, *project_text(p, name)) for name in ("CLAUDE.md", ".claude/CLAUDE.md")]
    found = [f for f in found if f[1] is not None]
    if not found:
        return [Fault("section-missing", "fault", "CLAUDE.md", "There is no CLAUDE.md, so no session learns the rules "
                      "of the workflow.", "Let the setup write it.", SETUP)]
    out = []
    has_section = [f for f in found if START.search(f[1]) and END.search(f[1], START.search(f[1]).end())]
    has_import = [f for f in found if IMPORT.search(without_code(f[1]))]
    name, _, where = found[0]
    if not has_section:
        out.append(Fault("section-missing", "fault", name, f"{name} {where} lacks the workflow's section between "
                         "`<!-- corpo:start -->` and `<!-- corpo:end -->`.", "Let the setup write the section.", SETUP))
    if not has_import:
        out.append(Fault("section-missing", "fault", name, f"{name} {where} does not import `@HANDOFF.md`, so sessions "
                         "start without the shared state.", "Add a line `@HANDOFF.md` to it, outside code marks.", SETUP))
    limit = p.settings["limits"]["claude_md_lines"]
    for name, text, where in found:
        size = len(text.splitlines())
        if size > limit:
            out.append(Fault("claude-md-over-limit", "fault", name, f"{name} {where} has {size:,} lines; the limit is "
                             f"{limit:,}. Every session loads all of it.",
                             "Move what only some files need into `.claude/rules/` with `paths:`, and drop what the "
                             "code already says.", SETUP))
    return out


def without_code(text: str) -> str:
    """The text without code blocks and code marks: Claude Code does not follow an import inside them."""
    lines = text.split("\n")
    inside = fenced([line.encode("utf-8", "replace") for line in lines])
    return "\n".join(re.sub(r"`[^`]*`", "", line) for line, code in zip(lines, inside) if not code)


def handoff_faults(p: Project) -> List[Fault]:
    branch, text = p.shared_copy("HANDOFF.md")
    where = f"on `{branch}`"
    if text is None:
        text, where = project_text(p, "HANDOFF.md")
    if text is None:
        return [Fault("handoff-missing", "fault", "HANDOFF.md", "There is no HANDOFF.md, the page on which every "
                      "session finds the present state.", "Let the setup write it.", SETUP)]
    limits, out = p.settings["limits"], []
    lines, size = len(text.splitlines()), len(text)
    if lines > limits["handoff_lines"] or size > limits["handoff_chars"]:
        out.append(Fault("handoff-over-limit", "fault", "HANDOFF.md",
                         f"HANDOFF.md {where} has {lines:,} lines and {size:,} characters; the limits are "
                         f"{limits['handoff_lines']:,} and {limits['handoff_chars']:,}.",
                         f"Move what is over to the end of {p.settings['history']}, word for word.", DIRECTOR))
    rows = [(n, len(line)) for n, line in enumerate(text.split("\n"), 1)
            if re.search(r"\b(PLAN|AREA)-\w", line) and line.lstrip().startswith(("|", "-", "*"))
            and len(line) > limits["handoff_row_chars"]]
    if rows:
        out.append(Fault("handoff-row-over-limit", "fault", "HANDOFF.md",
                         f"HANDOFF.md {where} has {count(len(rows), 'plan row')} over {limits['handoff_row_chars']:,} "
                         "characters: " + ", ".join(f"line {n} ({c:,})" for n, c in rows[:5]) + ".",
                         "Write them again from the status blocks, shorter.", DIRECTOR))
    return out


# ---- the plans and areas

def document_faults(p: Project, d: Document) -> List[Fault]:
    what = "area" if d.is_area else "plan"
    block = d.block
    if not block:
        if any(looks_finished(c.text) for c in [d.best, *d.others]):
            return []
        return [Fault("no-block", "fault", d.name, f"{d.name} in {d.best.place} has no status block and does not say "
                      "that it is finished.", "Write the block under the title; a finished one gets DONE in its title "
                      "instead.", manager(d))]
    out = []
    if block.finished:
        return out
    if block.faults:
        out.append(Fault("block-malformed", "fault", d.name, f"The status block of {d.name} in {d.best.place} does not "
                         f"have the agreed shape: {'; '.join(block.faults)}.", "Write the named lines again.", manager(d)))
    size, limit = len(block.text), p.settings["limits"]["status_block_chars"]
    if size > limit:
        out.append(Fault("block-over-limit", "fault", d.name, f"The status block of {d.name} has {size:,} characters; "
                         f"the limit is {limit:,}.", f"Shorten it; the detail belongs in the {what} file under it.",
                         manager(d)))
    if d.homeless and not awaits_the_setup(p, d):
        out.append(Fault("home-missing", "fault", d.name, f"The live copy of {d.name} cannot be found: {d.homeless}. "
                         f"The newest copy is in {d.best.place}.", "Correct the Home line on the branch where the "
                         f"{what} goes on.", manager(d)))
    old = stale(p, d)
    if old:
        out.append(Fault("stale-block", "fault", d.name, f"The status block of {d.name} may be out of date: {old}.",
                         "Bring the block up to date and commit the file alone.", manager(d)))
    return out


def awaits_the_setup(p: Project, d: Document) -> bool:
    """Whether the file was written by a setup that is not merged yet: its home, the shared branch, gets it with the
    settings of this folder."""
    return (p.settings.here and d.best.worktree is p.here and p.branch_name(d.block.home) == p.shared
            and p.shared_ref is not None and p.shared_text(FILE) is None and p.shared_text(d.name) is None)


def stale(p: Project, d: Document) -> Optional[str]:
    """Why the block is probably older than the work under it, or None.

    A block is rewritten when a step starts, stops or closes, not at every commit, and a wrong alarm teaches people to
    ignore the right ones. So the rule asks for several signs at once:

    1. The file is edited and was last saved more than 24 hours ago: the newest state never reached the others.
    2. Plans only: since the commit that last changed the text of the block itself (not the rest of the file), the
       home branch got 3 or more commits of its own, and the newest of them is more than 1 hour younger than the block
       when the block says that nobody runs, 24 hours when it names a running session.

    "Of its own" leaves out merges and what came in from the shared branch, commits that only touch plans, areas,
    HANDOFF.md, the history file, reports or prompts, and, when the home is the shared branch or two running plans
    have the same home, every commit that touches nothing of the plan's own Code line. The block's Updated line is not
    used: it is written by hand, and the commit's time is not.
    """
    copy = d.best
    if copy.edited:
        hours = (time.time() - copy.edited_at()) / 3600
        if hours > 24:
            return f"it was edited {hours / 24:.0f} days ago in {copy.place} and never committed" if hours >= 48 else \
                f"it was edited {hours:.0f} hours ago in {copy.place} and never committed"
    if d.is_area or d.homeless:
        return None
    written = block_commit(copy)
    if not written:
        return None
    sha, stamp = written
    at_home = [o for o in p.documents() if o is not d and o.block and not o.block.finished and not o.is_area
               and o.best.branch == copy.branch]
    crowded = copy.branch == p.shared or bool(at_home)
    code = d.block.paths()
    if crowded and not code:
        return None
    leave_out = ["HANDOFF.md", p.settings["history"], p.settings["reports"], p.settings["area_logs"],
                 p.settings["prompts"]]
    args = ["log", "--first-parent", "--no-merges", "--name-only", "--format=%x00%ct", f"{sha}..{copy.ref}"]
    if p.shared_ref and copy.branch != p.shared:
        args += ["--not", p.shared_ref]
    times = []
    for entry in (copy.git.out(*args) or "").split("\0")[1:]:
        time_line, _, names = entry.partition("\n")
        files = [n for n in names.split("\n") if n and not is_plan_file(n)]
        files = [n for n in files if n not in set(globs.matching(leave_out, files))]
        if globs.matching(code, files) if crowded else files:
            times.append(int(time_line))
    wait = STALE_HOURS_RUNNING if d.block.runs() else STALE_HOURS_IDLE
    if len(times) >= STALE_COMMITS and max(times) - stamp > wait * 3600:
        return (f"it was last changed {when(stamp)}, and since then its branch `{copy.branch}` got {len(times)} "
                f"commits of work, the last one {when(max(times))}")
    return None


def block_commit(copy):
    """(sha, time) of the commit that gave the block its present text; None when it is not committed as it stands."""
    history = [line.split(" ") for line in copy.git.lines("log", "-40", "--format=%H %ct", copy.ref, "--", copy.name)]
    held = copy.git.objects(f"{sha}:{copy.name}" for sha, _ in history)
    found = None
    for sha, stamp in history:
        data = held[f"{sha}:{copy.name}"]
        if data is None or copy.block.text not in data.decode("utf-8-sig", "replace").replace("\r\n", "\n"):
            break
        found = sha, int(stamp)
    return found


def folder_faults(p: Project) -> List[Fault]:
    """Two sessions in one folder overwrite each other's work, and the main checkout is where the user looks."""
    if not p.settings["worktrees"]:
        return []
    out, taken = [], {}
    main = next((w for w in p.worktrees if w.main), None)
    root = main.folder if main else p.top
    for d in p.documents():
        if not d.block or d.block.finished or not d.block.runs():
            continue
        if not d.homeless and not d.best.worktree:
            continue                            # it runs on another computer: its folders cannot be seen from here
        named = [t.strip() for t in TICKED.findall(d.block.fields["Running"])]
        trees = [w for w in p.worktrees if w.exists and any(is_folder(name, w, root) for name in named)]
        fix = "Give each running session a worktree of its own (`git worktree add`), and name its folder there."
        if any(w.main for w in trees):
            out.append(Fault("shared-folder", "fault", d.name, f"The Running line of {d.name} puts a session in the "
                             "main checkout, the folder that everybody shares.", fix, manager(d)))
        elif not trees:
            what = f"names `{named[0]}`, which is no worktree of this repository" if named else \
                "names no folder in backticks"
            out.append(Fault("shared-folder", "fault", d.name, f"The Running line of {d.name} {what}.", fix, manager(d)))
        for w in trees:
            taken.setdefault(w.folder, []).append(d)
    for folder, documents in taken.items():
        if len(documents) > 1:
            out.append(Fault("shared-folder", "fault", documents[0].name, " and ".join(d.name for d in documents)
                             + f" both have a session running in `{folder}`.",
                             "Let one of them stop, or move it to a worktree of its own.", manager(documents[-1])))
    return out


def is_folder(name: str, w, root: str) -> bool:
    """Whether a Running line's `name` means this worktree: its folder (absolute, or from the main checkout) or, as
    people write it too, its branch or the folder's last part."""
    path = name.replace("\\", "/").rstrip("/") or name
    return (folder_key(os.path.join(root, path)) == folder_key(w.folder)
            or path == w.branch or ("/" not in path and path == os.path.basename(w.folder)))


def overlap_notes(p: Project) -> List[Fault]:
    out = []
    for o in overlap.find(p):
        if not o.known:
            files = list(dict.fromkeys(o.changed + o.said))
            out.append(Fault("area-overlap", "note", o.plan.name, f"{o.plan.name} works on "
                             f"{count(len(files), 'file or path', 'files or paths')} that {o.area.name} owns "
                             f"({some(files, 3)}), and neither block names the other.",
                             f'Name {o.area.name} in the plan\'s "Touches other plans" line, and tell the area\'s '
                             "manager.", manager(o.plan)))
    return out


def faults(p: Project) -> List[Fault]:
    """Every fault, the setup's first."""
    out = setup_faults(p)
    for d in p.documents():
        out += document_faults(p, d)
    return out + folder_faults(p) + overlap_notes(p)


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="corpo check", description="Look for known faults in the project's setup. "
                                 "Changes nothing. The exit code is 0 with and without faults.")
    ap.add_argument("--json", action="store_true", help="print the faults as JSON")
    ap.add_argument("--no-fetch", action="store_true", help="do not ask the remote for news first")
    args = ap.parse_args(argv)
    p = Project(os.getcwd(), fetch=not args.no_fetch)
    found = faults(p)
    notes = sum(f.severity == "note" for f in found)
    if args.json:
        print(json.dumps({"set_up": bool(p.settings.source), "fetch_failed": p.fetch_failed,
                          "faults": [f._asdict() for f in found if f.severity == "fault"],
                          "notes": [f._asdict() for f in found if f.severity == "note"]}, ensure_ascii=False, indent=2))
        return 0
    if p.fetch_failed:
        print(f"WARNING: `git fetch {p.remote}` failed: what is said about {p.remote} may be old.")
    for f in found:
        print(f"[{f.code}]{' (note)' if f.severity == 'note' else ''} {f.message}\n  fix: {f.fix}\n  by: {f.who}\n")
    if not found:
        print("no faults found")
    else:
        print(f"{count(len(found) - notes, 'fault')}, {count(notes, 'note')}")
    return 0
