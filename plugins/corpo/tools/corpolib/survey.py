"""The facts of a repository that decide its setup: size, people, pace, busy folders, branches, files for agents.

`/corpo:init` starts its study with this. It reads git and a few file names, changes nothing and does not ask the remote.
Every part is cut to its largest entries, so that the output of a big repository fits on two screens as well.

The months are counted back from the last commit, not from today: a project that has rested for a year still shows where
its work was. Merges and commits by bots are left out of all counts. A commit counts once for a folder, however many
files it changes there.
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
from collections import Counter
from typing import Dict, List, NamedTuple

from .config import FILE
from .gather import count
from .gitio import UNSUPPORTED, Git, layout, read_text, top_folder

BOT = re.compile(r"\[bot\]|\bbot$|^dependabot|^renovate|^github-actions", re.I)
TAKEN_BACK = re.compile(r"\brevert(s|ed|ing)?\b|\broll(ed)? ?back\b|\bback(ed)? out\b", re.I)
PULL_REQUEST = re.compile(r"\(#\d+\)|pull request [#!]?\d+|!\d+\b", re.I)
AGENT_FILES = re.compile(r"(^|/)(CLAUDE(\.local)?\.md|AGENTS\.md|GEMINI\.md|HANDOFF\.md|HISTORY\.md|\.cursorrules|"
                         r"copilot-instructions\.md)$|(^|/)(PLAN|AREA)-[^/]*\.md$|^\.(claude|cursor|agents)/", re.I)
CHECKS = re.compile(r"^\.github/workflows/|^\.gitlab-ci|^\.circleci/|^azure-pipelines|^Jenkinsfile|^\.travis|"
                    r"^\.pre-commit-config|^(Makefile|makefile|justfile|tox\.ini|noxfile\.py|package\.json|pyproject\.toml|"
                    r"Cargo\.toml|go\.mod|pom\.xml|build\.gradle(\.kts)?|CMakeLists\.txt|Gemfile|composer\.json|mix\.exs)$"
                    r"|\.(sln|slnx)$")
HOOKS = ("pre-commit", "prepare-commit-msg", "commit-msg", "post-commit")
HOOK_FILES = re.compile(r"\.pre-commit-config\.ya?ml$|\.husky/(pre-commit|commit-msg)$|(\.lintstagedrc|lint-staged\.config)|"
                        r"\.?lefthook\.(ya?ml|toml|json)$")
PAPERS = re.compile(r"^(CONTRIBUTING|ROADMAP|TODO|CHANGES|CHANGELOG|ARCHITECTURE|CODEOWNERS)[^/]*$|"
                    r"^\.github/(CODEOWNERS|pull_request_template\.md|CONTRIBUTING\.md)$", re.I)


class Commit(NamedTuple):
    sha: str
    day: datetime.date
    author: str
    subject: str
    files: List[str]


def months_before(day: datetime.date, months: int) -> datetime.date:
    at = day.year * 12 + day.month - 1 - months
    for last in (day.day, 30, 29, 28):
        try:
            return datetime.date(at // 12, at % 12 + 1, last)
        except ValueError:
            pass
    raise AssertionError("every month has 28 days")


def commits(git: Git, since: datetime.date) -> List[Commit]:
    """The commits since that day, merges left out. Renames are not looked for: that would read the files' contents."""
    text = git.out("log", "--no-merges", "--no-renames", "--name-only", f"--since={since.isoformat()} 00:00",
                   "--format=%x00%h%x01%cd%x01%an%x01%s%x01", "--date=format:%Y-%m-%d", "HEAD") or ""
    found = []
    for entry in text.split("\0")[1:]:
        sha, day, author, subject, files = entry.split("\1", 4)
        found.append(Commit(sha, datetime.date.fromisoformat(day), author, subject,
                            [name for name in files.split("\n") if name]))
    return found


def folders(names, depth: int) -> Dict[str, int]:
    """{folder: how many of the files lie in it}, for the folders of exactly this depth, and for files above it theirs."""
    found: Counter = Counter()
    for name in names:
        parts = name.split("/")[:-1]
        found["/".join(parts[:depth]) + "/" if parts else "(top folder)"] += 1
    return found


def table(counted: Counter, most: int, what: str = "") -> List[str]:
    rows = sorted(counted.items(), key=lambda item: (-item[1], item[0]))
    lines = [f"  {number:>7,}  {name}" for name, number in rows[:most]]
    return lines + ([f"           and {len(rows) - most:,} more{what}"] if len(rows) > most else [])


def listed(names: List[str], most: int) -> str:
    return (", ".join(names[:most]) + (f" and {len(names) - most:,} more" if len(names) > most else "")) or "none"


# ---- the parts of the output

def state(git: Git, top: str) -> List[str]:
    lines = [f"Repository: `{top}`"]
    changed = git.lines("status", "--porcelain")
    lines.append(f"Checked out: {git.out('branch', '--show-current') or 'no branch'}, "
                 + (f"{count(len(changed), 'uncommitted file')}" if changed else "no uncommitted files"))
    for remote in git.lines("remote"):
        lines.append(f"Remote: {remote}, {re.sub(r'//[^/@]+@', '//', git.out('remote', 'get-url', remote) or '')}")
    if not git.lines("remote"):
        lines.append("Remote: none")
    elif len(git.lines("remote")) > 1:
        lines.append("Several remotes: often one is this user's fork and one the team's repository. Ask which is which.")
    fetched = os.path.join(top, git.out("rev-parse", "--git-path", "FETCH_HEAD") or "")
    if os.path.isfile(fetched):
        lines.append(f"Last fetched: {datetime.date.fromtimestamp(os.path.getmtime(fetched))}")
    trees = [line[len("worktree "):] for line in git.lines("worktree", "list", "--porcelain")
             if line.startswith("worktree ")]
    if len(trees) > 1:
        lines.append(f"Worktrees: {listed(trees, 6)}")
    if not layout(git).supported:
        lines.append(f"UNSUPPORTED: {UNSUPPORTED}.")
    if git.out("rev-parse", "--is-shallow-repository") == "true":
        lines.append("WARNING: this is a shallow clone: git has only the newest commits, so the counts below are too low.")
    return lines


def commit_hooks(git: Git, top: str, files: List[str]) -> str:
    """What runs at a commit here. Such a tool may put uncommitted files aside while it works, also another session's."""
    found = [name for name in files if HOOK_FILES.match(name)]
    package = os.path.join(top, "package.json")
    if "package.json" in files and os.path.isfile(package) and '"lint-staged"' in read_text(package):
        found.append("lint-staged in package.json")
    own = git.out("config", "core.hooksPath")
    if own:
        found.append(f"core.hooksPath = {own}")
    folder = os.path.join(top, git.out("rev-parse", "--git-path", "hooks") or "")
    found += [f"the hook {name} in {'that folder' if own else 'git itself'}" for name in HOOKS
              if os.access(os.path.join(folder, name), os.X_OK)]
    return "Commit hooks: " + (listed(found, 8) if found else "none")


def size(files: List[str]) -> List[str]:
    kinds = Counter(os.path.splitext(name)[1].lower() or "(none)" for name in files)
    return ["", f"## Size: {count(len(files), 'tracked file')}",
            "Kinds: " + ", ".join(f"{kind} {number:,}" for kind, number in kinds.most_common(8)),
            "Files by folder:"] + table(folders(files, 2), 20, " folders")


def people(found: List[Commit], bots: int, since, last, total) -> List[str]:
    weeks = max(1, (last - since).days / 7)
    lines = ["", f"## People and pace, {since} to {last}",
             f"The last commit is from {last}; {total:,} commits in all.",
             f"In these months: {count(len(found), 'commit')} by people ({len(found) / weeks:.1f} a week)"
             + (f", {bots:,} by bots" if bots else "")]
    pace = Counter(commit.day.strftime("%Y-%m") for commit in found)
    lines.append("By month: " + (", ".join(f"{month} {pace[month]}" for month in sorted(pace)) or "none"))
    return lines + ["Commits by author:"] + table(Counter(commit.author for commit in found), 10, " people")


def work(found: List[Commit]) -> List[str]:
    lines = ["", "## Where the work was in these months: commits that changed something there"]
    shown = None
    for depth, title, most in ((2, "Folders, two levels deep:", 12), (3, "Folders, three levels deep:", 15)):
        counted: Counter = Counter()
        for commit in found:
            counted.update(folders(commit.files, depth).keys())
        if counted != shown:                    # a small project has no third level
            lines += [title] + table(counted, most)
        shown = counted
    single = Counter(name for commit in found for name in set(commit.files))
    lines += ["Files:"] + table(Counter({name: n for name, n in single.items() if n > 1}), 10)
    back = [commit for commit in found if TAKEN_BACK.search(commit.subject)]
    if back:
        lines += ["Taken back:"] + [f"  {c.day} {c.sha} {c.subject[:100]}" for c in back[:8]]
    return lines


def branches(git: Git, since) -> List[str]:
    refs = git.lines("for-each-ref", "--sort=-committerdate", "refs/heads", "refs/remotes",
                     "--format=%(committerdate:short) %(refname)")
    refs = [ref for ref in refs if not ref.endswith("/HEAD")]
    names = [ref.split("/", 2)[2] if "refs/heads/" in ref else ref.split("/", 3)[3] for ref in refs]
    lines = ["", f"## Branches: {len(refs)} (local and fetched), the last changed first"]
    lines += ["  " + ref.replace("refs/heads/", "", 1).replace("refs/remotes/", "", 1) for ref in refs[:12]]
    usual = [name for name in ("dev", "develop", "main", "master", "trunk", "stable", "staging") if name in names]
    lines.append(f"Names that often hold shared work, of those there are: {listed(usual, 7)}")
    merged = git.lines("log", "--first-parent", "--format=%s", f"--since={since.isoformat()} 00:00", "HEAD")
    return lines + [f"Of the last {count(len(merged), 'commit')} that this branch got directly, "
                    f"{sum(bool(PULL_REQUEST.search(line)) for line in merged):,} name a pull request."]


def agent_files(git: Git, top: str, files: List[str]) -> List[str]:
    modes = {}
    for line in git.lines("ls-files", "--stage"):
        facts, _, name = line.partition("\t")
        modes[name] = facts.split(" ")[0]
    lines = ["", "## Files for Claude and other agents, and the state of the work"]
    names = [name for name in files if AGENT_FILES.search(name)]
    main = layout(git).main or top
    private = [name for name in Git(main).lines(
        "ls-files", "--others", "--", "CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "HANDOFF.md",
        "HISTORY.md", ".claude/rules", ".claude/settings.json", ".claude/settings.local.json", FILE) if name not in modes]
    for name in names[:25] + private:
        path = os.path.join(main if name in private else top, *name.split("/"))
        if modes.get(name) == "120000":
            target = git.objects([f"HEAD:{name}"])[f"HEAD:{name}"] or b"?"
            note = f"a symbolic link to {target.decode('utf-8', 'replace').strip()}"
        else:
            note = count(len(read_text(path).splitlines()), "line") if os.path.isfile(path) else "not in this folder"
        lines.append(f"  {name}: {note}" + ("" if name in modes else ", NOT TRACKED by git"))
    if len(names) > 25:
        lines.append(f"  and {len(names) - 25:,} more")
    if len(lines) == 2:
        lines.append("  none")
    if not layout(git).main:
        lines.append("The user's main folder cannot be told from here, so files that they keep out of git there are missing above.")
    elif private:
        lines.append("Private, in the user's main folder only: a setup must not commit a file of that name, because the merge "
                     "or a switch of branches would overwrite theirs")
    ignored = [name for name in ("CLAUDE.md", "HANDOFF.md", FILE, ".claude/settings.json", ".claude/rules/a.md")
               if name not in modes and name not in private and git.run("check-ignore", "--quiet", name).returncode == 0]
    if ignored:
        lines.append(f"Ignored by git and not there: a setup must name each in its proposal and add it with `git add -f`: "
                     f"{', '.join(ignored)}")
    if git.run("check-ignore", "--quiet", ".claude/worktrees/x").returncode != 0:
        lines.append("`.claude/worktrees/` is not ignored yet.")
    return lines


def survey(folder: str, months: int) -> List[str]:
    top = top_folder(folder)
    git = Git(top)
    files = git.lines("ls-files")
    lines = state(git, top) + [commit_hooks(git, top, files)] + size(files)
    newest = git.out("log", "-1", "--format=%cd", "--date=format:%Y-%m-%d", "HEAD")
    if newest:
        last = datetime.date.fromisoformat(newest)
        since = months_before(last, months)
        found = commits(git, since)
        mine = [commit for commit in found if not BOT.search(commit.author)]
        lines += people(mine, len(found) - len(mine), since, last, git.number("rev-list", "--count", "HEAD") or 0)
        lines += work(mine) + branches(git, since)
    else:
        lines += ["", "There is no commit yet."]
    lines += agent_files(git, top, files)
    return lines + ["", "## Where to read on",
                    f"Tests and builds: {listed([name for name in files if CHECKS.search(name)], 25)}",
                    f"Documents: {listed([name for name in files if PAPERS.search(name)], 12)}",
                    "", "Nothing was changed, and the remote was not asked."]


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="corpo survey", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--months", type=int, default=6, metavar="N", help="how far back from the last commit (default: 6)")
    args = ap.parse_args(argv)
    if not 1 <= args.months <= 240:
        ap.error("--months must be between 1 and 240")
    print("\n".join(survey(os.getcwd(), args.months)))
    return 0
