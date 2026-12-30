"""Asking git questions: no shell, UTF-8 everywhere, no locks taken in folders where other sessions work."""
from __future__ import annotations

import os
import subprocess
from typing import Dict, List, NamedTuple, Optional


class CannotRun(Exception):
    """The command cannot run here at all. The message is one plain sentence for the user."""


class Ref(NamedTuple):
    """A branch as this repository knows it: its own, or its last fetched copy of the remote's."""
    full: str                   # refs/heads/x or refs/remotes/origin/x
    branch: str                 # x
    remote: Optional[str]       # None for a local branch
    sha: str


class Git:
    """git run in one folder."""

    def __init__(self, folder):
        self.folder = str(folder)

    def run(self, *args, data=None, timeout=None):
        env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", LC_ALL="C")
        given = {"input": data} if data is not None else {"stdin": subprocess.DEVNULL}
        try:
            return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=self.folder, env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, **given)
        except (FileNotFoundError, NotADirectoryError):
            if not os.path.isdir(self.folder):
                raise CannotRun(f"the folder {self.folder} does not exist") from None
            raise CannotRun("git was not found: install it and open a new terminal") from None

    def out(self, *args) -> Optional[str]:
        """What git printed, or None when it failed."""
        done = self.run(*args)
        return done.stdout.decode("utf-8", "replace").rstrip("\r\n") if done.returncode == 0 else None

    def lines(self, *args) -> List[str]:
        return [line for line in (self.out(*args) or "").split("\n") if line]

    def number(self, *args) -> Optional[int]:
        text = self.out(*args)
        return int(text) if text and text.isdigit() else None

    def objects(self, names) -> Dict[str, Optional[bytes]]:
        """{name: content} for names like `<ref>:<path>`, read by one git process; None for what does not exist."""
        names = list(dict.fromkeys(names))
        if not names:
            return {}
        data = self.run("cat-file", "--batch", data="".join(n + "\n" for n in names).encode("utf-8")).stdout
        found, at = {}, 0
        for name in names:
            end = data.find(b"\n", at)
            if end < 0:
                found[name] = None
                continue
            head, at = data[at:end].split(b" "), end + 1
            if len(head) >= 3 and head[-1].isdigit() and head[-2] in (b"blob", b"tree", b"commit", b"tag"):
                size = int(head[-1])
                found[name], at = data[at:at + size], at + size + 1
            else:
                found[name] = None
        return found

    def newer(self, local: str, remote: str) -> str:
        """Of a branch and its fetched copy the one that holds all of the other; the local one when neither does."""
        return remote if self.run("merge-base", "--is-ancestor", local, remote).returncode == 0 else local

    def branches(self) -> List[Ref]:
        """Every local branch and every fetched copy of a remote's branch, the latest commit first."""
        found = []
        for line in self.lines("for-each-ref", "--sort=-committerdate",
                               "--format=%(objectname) %(refname)", "refs/heads", "refs/remotes"):
            sha, _, full = line.partition(" ")
            if full.startswith("refs/heads/"):
                found.append(Ref(full, full[len("refs/heads/"):], None, sha))
            else:
                remote, _, branch = full[len("refs/remotes/"):].partition("/")
                if branch and branch != "HEAD":
                    found.append(Ref(full, branch, remote, sha))
        return found


def top_folder(folder) -> str:
    """The top folder of the checkout that holds `folder`."""
    top = Git(folder).out("rev-parse", "--show-toplevel")
    if not top:
        raise CannotRun("this folder is not inside a git repository's checkout")
    return top


UNSUPPORTED = ("this layout is not supported: git's own data lies apart from the project's folder (a bare repository, or "
               "`git init --separate-git-dir`), so the main folder cannot be told from every worktree. A plain `git clone` "
               "works")


class Layout(NamedTuple):
    main: Optional[str]         # the main checkout's top folder, None when it cannot be told from here
    supported: bool             # whether every worktree of this repository can tell it


def layout(git: Git) -> Layout:
    """Where the main checkout is. `git worktree list` begins with it, but git only guesses its folder from that of its
    own data: right in a plain clone, wrong in a submodule (where that data knows better) and with a separate one."""
    first = (git.out("worktree", "list", "--porcelain") or "").split("\n\n")[0].split("\n")
    if not first[0].startswith("worktree ") or "bare" in first:
        return Layout(None, False)
    listed = first[0][len("worktree "):]
    told = Git(listed).out("rev-parse", "--show-toplevel") if os.path.isdir(listed) else None
    here = git.lines("rev-parse", "--show-toplevel", "--git-dir", "--git-common-dir")
    if len(here) == 3 and same_folder(*(os.path.join(git.folder, path) for path in here[1:])):
        return Layout(here[0], bool(told) and same_folder(told, here[0]))
    return Layout(told, bool(told))


def main_folder(git: Git) -> Optional[str]:
    return layout(git).main


def private_copy(git: Git, name: str) -> Optional[str]:
    """The path of a file that lies in the main checkout and is not in git there; None when there is none."""
    top = main_folder(git)
    path = os.path.join(top, *name.split("/")) if top else ""
    if not os.path.isfile(path) or Git(top).run("ls-files", "--error-unmatch", "--", name).returncode == 0:
        return None
    return path


def read_text(path) -> str:
    """A text file as the programs here see it: UTF-8, no byte order mark, plain line feeds."""
    with open(path, "rb") as f:
        return as_text(f.read())


def as_text(data: bytes) -> str:
    return data.decode("utf-8-sig", "replace").replace("\r\n", "\n")


def same_folder(a, b) -> bool:
    return folder_key(a) == folder_key(b)


def folder_key(path) -> str:
    """One spelling for a folder, whatever the slashes, letter case (on Windows) and symbolic links."""
    return os.path.normcase(os.path.realpath(str(path))).replace("\\", "/")


def config_folder() -> str:
    """The user's Claude Code folder."""
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
