"""A picture of the whole repository: its worktrees, and every plan and area with the copy that counts.

A plan or area file is copied into every branch that is made while it exists, so the same file lies in many
folders, most of them old. The copy that counts is the one on its HOME, the branch that its own status block
names. `Project.documents()` finds that copy, also when no folder has the branch checked out, and keeps the others
aside, so that nobody reads an old state for the present one.
"""
from __future__ import annotations

import datetime
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, NamedTuple, Optional, Tuple

from . import blocks, config
from .gitio import Git, Ref, as_text, folder_key, layout, read_text, top_folder


class Change(NamedTuple):
    """The last commit that changed a file."""
    sha: str
    time: int


class Worktree:
    """One folder that has this repository checked out."""

    def __init__(self, folder: str, head: Optional[str], branch: Optional[str], main: bool, exists: bool):
        self.folder, self.head, self.branch, self.main, self.exists = folder, head, branch, main, exists
        self.git = Git(folder)
        self.changed: List[str] = []        # the paths of uncommitted files, as `git status` prints them

    @property
    def label(self) -> str:
        if self.branch:
            return self.branch
        return f"no branch, detached at {self.head[:8]}" if self.head else "no branch"


class Copy:
    """One copy of a plan or area file: in a worktree's folder, or only on a branch."""

    def __init__(self, project, name: str, text: str, branch: Optional[str], worktree=None, ref: str = "HEAD"):
        self.project, self.name, self.text, self.branch = project, name, text, branch
        self.worktree, self.ref = worktree, ref
        self.block = blocks.find(text, name)
        self.edited = bool(worktree) and name in worktree.changed
        self._change: Optional[List[Optional[Change]]] = None

    @property
    def git(self) -> Git:
        return self.worktree.git if self.worktree else self.project.git

    @property
    def place(self) -> str:
        if self.worktree:
            return f"`{self.worktree.folder}` (branch `{self.branch}`)" if self.branch else f"`{self.worktree.folder}`"
        shown = self.ref.replace("refs/heads/", "", 1).replace("refs/remotes/", "", 1)
        behind = any(w.branch == self.branch for w in self.project.worktrees)
        return f"the branch `{shown}` ({'its folder here is behind' if behind else 'no folder here has it checked out'})"

    def last_change(self) -> Optional[Change]:
        """The last commit on this copy's branch that changed the file, None when it was never committed."""
        if self._change is None:
            line = self.git.out("log", "-1", "--format=%H %ct", self.ref, "--", self.name)
            sha, _, time = (line or "").partition(" ")
            self._change = [Change(sha, int(time)) if time.isdigit() else None]
        return self._change[0]

    def edited_at(self) -> float:
        return os.path.getmtime(os.path.join(self.worktree.folder, self.name))

    def age(self):
        """Sorts copies from old to new; of two that are equal, the one on a branch comes last."""
        change = self.last_change()
        time = self.edited_at() if self.edited or (self.worktree and not change) else change.time if change else 0
        updated = self.block.updated if self.block and self.block.updated else datetime.datetime.min
        return time, updated, self.branch is not None


class Document:
    """A plan or an area: the copy that counts, and the others."""

    def __init__(self, name: str, best: Copy, others: List[Copy], homeless: Optional[str]):
        self.name, self.best, self.others = name, best, others
        self.homeless = homeless            # why `best` is not the home copy, None when it is

    @property
    def is_area(self) -> bool:
        return blocks.is_area_file(self.name)

    @property
    def block(self) -> Optional[blocks.Block]:
        return self.best.block


class Project:
    def __init__(self, folder, fetch: bool = True):
        self.top = top_folder(folder)
        self.git = Git(self.top)
        self.settings = config.load(self.top)
        self.remote = self.settings["remote"]
        self.has_remote = self.remote in self.git.lines("remote")
        self.fetch_failed = False
        if fetch and self.has_remote:
            self.fetch_failed = not self._fetch()
            if not self.settings.here:                  # the settings came from a branch: read what was fetched
                self.settings = config.load(self.top)
        self.refs: List[Ref] = [r for r in self.git.branches() if r.remote in (None, self.remote)]
        self.by_full = {r.full: r for r in self.refs}
        self.author = config.author(self.git, self.settings)
        self.layout = layout(self.git)
        self.worktrees = self._worktrees()
        self.here = next((w for w in self.worktrees if folder_key(w.folder) == folder_key(self.top)), None)
        self.shared = self.settings["shared_branch"]
        # Branches are compared with what has been pushed, so the remote's copy comes first, unless this project never
        # pushes. A file of the shared branch is read by `shared_copy` instead: from the newest copy, pushed or not.
        copies = [f"refs/remotes/{self.remote}/{self.shared}", f"refs/heads/{self.shared}"]
        self.shared_ref = next((full for full in (copies if self.settings["push"] else copies[::-1])
                                if full in self.by_full), None)
        self._documents: Optional[List[Document]] = None

    def _fetch(self) -> bool:
        try:
            return self.git.run("fetch", "--quiet", self.remote, timeout=60).returncode == 0
        except subprocess.TimeoutExpired:
            return False

    @property
    def shared_label(self) -> str:
        if not self.shared_ref:
            return self.shared
        return f"{self.remote}/{self.shared}" if self.shared_ref.startswith("refs/remotes/") else self.shared

    def _worktrees(self) -> List[Worktree]:
        found: List[Worktree] = []
        entries = (self.git.out("worktree", "list", "--porcelain") or "").split("\n\n")
        for number, entry in enumerate(entries):        # git lists the main checkout first
            facts = dict((line.partition(" ")[0], line.partition(" ")[2]) for line in entry.split("\n") if line)
            if "worktree" not in facts or "bare" in facts:
                continue
            branch = facts.get("branch", "").replace("refs/heads/", "", 1) or None
            folder = facts["worktree"] if number else self.layout.main
            if not folder:
                continue                                # git's own data, not a checkout
            head = facts.get("HEAD")
            head = None if not head or not head.strip("0") else head
            found.append(Worktree(folder, head, branch, number == 0, os.path.isdir(folder)))

        def status(w: Worktree):
            if w.exists:
                w.changed = [path_of(line) for line in w.git.lines("status", "--porcelain")]
        if found:
            with ThreadPoolExecutor(8) as pool:
                list(pool.map(status, found))
        return found

    def branch_exists(self, branch: str) -> bool:
        return any(r.branch == branch for r in self.refs)

    def branch_name(self, name: Optional[str]) -> Optional[str]:
        """A branch as a block writes it, without the remote's name in front."""
        if name and name.startswith(self.remote + "/") and not self.branch_exists(name):
            return name[len(self.remote) + 1:]
        return name

    def branch_ref(self, branch: str) -> Optional[str]:
        """The newest state of a branch: the remote's copy when it holds all of the local one, else the local one."""
        local, remote = f"refs/heads/{branch}", f"refs/remotes/{self.remote}/{branch}"
        if local in self.by_full and remote in self.by_full:
            return local if self.by_full[local].sha == self.by_full[remote].sha else self.git.newer(local, remote)
        return local if local in self.by_full else remote if remote in self.by_full else None

    def shared_counts(self) -> Tuple[int, int]:
        """(commits of the shared branch here that were not pushed, commits on the remote that are not here)."""
        local, remote = f"refs/heads/{self.shared}", f"refs/remotes/{self.remote}/{self.shared}"
        if local not in self.by_full or remote not in self.by_full:
            return 0, 0
        counts = (self.git.out("rev-list", "--left-right", "--count", f"{local}...{remote}") or "0 0").split()
        return int(counts[0]), int(counts[1])

    def shared_copy(self, path: str) -> Tuple[str, Optional[str]]:
        """(branch, text) of a file on the shared branch, from its newest state: here or on the remote. Did both go on,
        it is the copy that was changed last."""
        refs = [ref for ref in (f"refs/heads/{self.shared}", f"refs/remotes/{self.remote}/{self.shared}")
                if ref in self.by_full]
        if not refs:
            return self.shared, None
        held = self.git.objects(f"{ref}:{path}" for ref in refs)
        best = refs[-1]
        if len(refs) == 2 and held[f"{refs[0]}:{path}"] != held[f"{refs[1]}:{path}"]:
            ahead, behind = self.shared_counts()
            if ahead and behind:
                best = max(refs, key=lambda ref: self.git.number("log", "-1", "--format=%ct", ref, "--", path) or 0)
            elif ahead:
                best = refs[0]
        data = held[f"{best}:{path}"]
        return best.replace("refs/heads/", "", 1).replace("refs/remotes/", "", 1), None if data is None else as_text(data)

    def shared_text(self, path: str) -> Optional[str]:
        return self.shared_copy(path)[1]

    def documents(self) -> List[Document]:
        """Every plan and area, plans first, each with the copy that counts."""
        if self._documents is None:
            self._documents = self._find_documents()
        return self._documents

    def _find_documents(self) -> List[Document]:
        copies: Dict[str, List[Copy]] = {}
        for w in self.worktrees:
            if w.exists:
                for name in sorted(os.listdir(w.folder)):
                    path = os.path.join(w.folder, name)
                    if blocks.is_plan_file(name) and os.path.isfile(path):
                        copies.setdefault(name, []).append(Copy(self, name, read_text(path), w.branch, w))

        # Then the branches, from git: those that no folder has checked out, and those whose folder is behind the
        # remote. One git process lists the files at the top of all of them, one more reads the plan files.
        in_folders = {w.branch for w in self.worktrees if w.exists}
        listed = self.git.objects(f"{r.full}^{{tree}}" for r in self.refs)
        names = {r.full: plan_files(listed[f"{r.full}^{{tree}}"]) for r in self.refs}
        refs = {branch: self.branch_ref(branch) for branch in {r.branch for r in self.refs if names[r.full]}}
        refs = {branch: ref for branch, ref in refs.items()
                if branch not in in_folders or ref.startswith("refs/remotes/")}
        texts = self.git.objects(f"{ref}:{name}" for ref in refs.values() for name in names[ref])
        merged = set(self.git.lines("for-each-ref", "--format=%(refname)", f"--merged={self.shared_ref}")
                     ) if self.shared_ref else set()
        for branch, ref in sorted(refs.items()):
            for name in names[ref]:
                copy = Copy(self, name, as_text(texts[f"{ref}:{name}"] or b""), branch, ref=ref)
                known = copies.get(name, [])
                if any(c.branch == branch and c.text == copy.text for c in known):
                    continue
                at_home = bool(copy.block) and self.branch_name(copy.block.home) == branch
                # A plan that lies in no folder and not on the shared branch counts when its own branch claims it
                # and has unmerged work; otherwise it was deleted since.
                if branch == self.shared or (at_home and (known or ref not in merged)):
                    copies.setdefault(name, []).append(copy)

        found = [self._choose(name, copies[name]) for name in sorted(copies)]
        return sorted(found, key=lambda d: d.is_area)

    def _choose(self, name: str, copies: List[Copy]) -> Document:
        with_block = [c for c in copies if c.block]
        at_home = [c for c in with_block if c.branch and self.branch_name(c.block.home) == c.branch]
        if at_home:
            # Two branches can both call themselves home, after a merge that changed the Home line on one side only.
            best, why = at_home[0] if len(at_home) == 1 else max(at_home, key=Copy.age), None
        elif with_block:
            best = with_block[0] if len(with_block) == 1 else max(with_block, key=Copy.age)
            why = self._why_homeless(name, best, copies)
        else:
            shared = [c for c in copies if c.branch == self.shared] or copies
            best, why = shared[0] if len(shared) == 1 else max(shared, key=Copy.age), None
        return Document(name, best, [c for c in copies if c is not best], why)

    def _why_homeless(self, name: str, best: Copy, copies: List[Copy]) -> str:
        home = self.branch_name(best.block.home)
        if not home:
            return "its Home line names no branch"
        if not self.branch_exists(home) and not any(w.branch == home for w in self.worktrees):
            return f"its Home line names the branch `{home}`, which does not exist"
        there = next((c for c in copies if c.branch == home), None)
        if there and not there.block:
            return f"the copy on its home branch `{home}` has no status block"
        if there:
            return f"the copy on `{home}` names another home, `{there.block.home}`"
        return f"its home branch `{home}` has no {name}"


def path_of(line: str) -> str:
    """The path in a line of `git status --porcelain`; for a renamed file its new name."""
    path = line[3:]
    if line[:1] in "RC" and " -> " in path:
        path = path.split(" -> ", 1)[1]
    return path.strip('"')


def plan_files(tree: Optional[bytes]) -> List[str]:
    """The plan and area files in git's binary form of a folder: `<mode> <name> NUL <20 or 32 raw bytes>` each."""
    entries: list = []
    if not tree:
        return []
    for size in (20, 32):                           # SHA-1 and SHA-256 repositories
        entries, at = [], 0
        while at < len(tree):
            space, end = tree.find(b" ", at), tree.find(b"\0", at)
            if not at < space < end or not tree[at:space].isdigit() or end + 1 + size > len(tree):
                break
            entries.append((tree[at:space], tree[space + 1:end].decode("utf-8", "replace")))
            at = end + 1 + size
        if at == len(tree):
            break
    return [name for mode, name in entries if mode.startswith(b"100") and blocks.is_plan_file(name)]
