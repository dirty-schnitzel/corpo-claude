"""What the tests share: temporary git repositories, status blocks, and running the corpo command.

Nothing here reads or changes the user's own git or Claude Code settings: both are pointed at empty places.
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "corpo"
TOOLS = PLUGIN / "tools"
sys.path.insert(0, str(TOOLS))

for _name in list(os.environ):
    if _name.startswith(("CLAUDE", "CORPO", "GIT_")):
        del os.environ[_name]
os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

HOUR = 3600
SETTINGS = '{"version": 1}\n'
CLAUDE_MD = ("# The project\n\n<!-- corpo:start -->\n## How we work\nIn sessions with roles.\n<!-- corpo:end -->\n\n"
             "@HANDOFF.md\n")
HANDOFF = "# Handoff\n\n| Plan | State |\n|---|---|\n"


def remove(folder):
    """Remove a tree with git's read-only files in it, which Windows refuses to delete as they are."""
    for base, _, names in os.walk(folder):
        for name in names:
            try:
                os.chmod(os.path.join(base, name), stat.S_IWRITE | stat.S_IREAD)
            except OSError:
                pass
    shutil.rmtree(folder, ignore_errors=True)


class Case(unittest.TestCase):
    """A test with a temporary folder of its own (with a space in its path) and an empty Claude Code folder."""

    def setUp(self):
        self.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="corpo test ")))
        self.addCleanup(remove, self.tmp)
        self.claude = self.tmp / "claude config"
        self.env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.claude), PYTHONDONTWRITEBYTECODE="1")

    def corpo(self, *args, cwd, given="", env=None, code=0):
        """Run `corpo <args>` in `cwd`; returns its output. The exit code must be `code`."""
        done = subprocess.run([sys.executable, str(TOOLS / "corpo.py"), *map(str, args)], cwd=str(cwd),
                              input=given.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=dict(self.env, **(env or {})))
        out, err = done.stdout.decode("utf-8"), done.stderr.decode("utf-8")
        self.assertNotIn("Traceback", err)
        self.assertEqual(done.returncode, code, out + err)
        return out + err


class Repo:
    """A checkout made by a test."""

    def __init__(self, folder, branch="dev", make=True):
        self.folder = Path(folder)
        if make:
            self.folder.mkdir(parents=True)
            self.git("init", "--quiet")
            self.git("symbolic-ref", "HEAD", "refs/heads/" + branch)
            self.git("config", "user.name", "tester")
            self.git("config", "user.email", "tester@example.com")

    def git(self, *args, ago=None):
        env = dict(os.environ)
        if ago is not None:
            stamp = f"{int(time.time() - ago)} +0000"
            env.update(GIT_COMMITTER_DATE=stamp, GIT_AUTHOR_DATE=stamp)
        done = subprocess.run(["git", *args], cwd=str(self.folder), env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        text = done.stdout.decode("utf-8", "replace")
        if done.returncode:
            raise AssertionError(f"git {' '.join(args)}: {text}")
        return text.strip()

    def write(self, **files):
        """Write files, given as {path: text or bytes} through `**`."""
        for name, text in files.items():
            path = self.folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)

    def commit(self, subject, files=None, ago=0):
        """Write `files` ({path: text}) and commit exactly them, `ago` seconds in the past."""
        files = files or {}
        self.write(**files)
        if files:
            self.git("add", "--", *files)
        self.git("commit", "--quiet", "--allow-empty", "-m", subject, ago=ago)

    def worktree(self, name, branch, start="HEAD"):
        """A worktree beside the checkout, on a new branch."""
        folder = self.folder.parent / name
        self.git("worktree", "add", "--quiet", "-b", branch, str(folder), start)
        return Repo(folder, make=False)

    def with_origin(self):
        """A bare repository as `origin`."""
        bare = self.folder.parent / "origin.git"
        self.git("init", "--quiet", "--bare", str(bare))
        self.git("remote", "add", "origin", str(bare))
        return self


def plan(topic, home, state="APPROVED 2026-03-01", extra="", leave_out=(), folder="", **fields):
    """The text of a plan file with a good status block; `fields` replaces lines, with _ for a space in the name."""
    lines = {"Plan": f"{topic} - {state}", "Home": f"`{home}` (`{folder or home}`)", "Updated": "2026-03-02 10:00",
             "Now": "step 1 waiting to start", "Running": "nobody", "Waiting on the user": "nothing",
             "Blocked by": "nothing", "Needs": "nothing", "Next": "step 2", "Code": "nothing",
             "Touches other plans": "nothing", "Done": "nothing"}
    return document(topic, "plan", lines, fields, leave_out, extra)


def area(topic, home="dev", state="ACTIVE", extra="", leave_out=(), **fields):
    lines = {"Area": f"{topic} - {state}", "Home": f"`{home}`", "Updated": "2026-03-02 10:00", "Owns": "nothing",
             "Now": "no round open", "Running": "nobody", "Waiting on the user": "nothing", "Blocked by": "nothing",
             "Needs": "nothing", "Next": "nothing", "Touches plans": "nothing",
             "Last round": f"none (log: `docs/areas/{topic}/`)"}
    return document(topic, "area", lines, fields, leave_out, extra)


def document(topic, what, lines, fields, leave_out, extra):
    lines.update({name.replace("_", " "): text for name, text in fields.items()})
    body = "".join(f"- **{name}:** {text}\n" for name, text in lines.items() if name not in leave_out)
    return (f"# The {what} for {topic}\n\n<!-- status: kept by this {what}'s manager, read by /corpo:director -->\n"
            f"## Status\n{body}<!-- /status -->\n\n## Decisions in force\n{extra}")


def set_up(repo, settings=None, ago=0, **files):
    """The first commit of a project that is set up for corpo. It has a main branch, as every project has."""
    start = {".claude/corpo.json": json.dumps(settings) if settings else SETTINGS, "CLAUDE.md": CLAUDE_MD,
             "HANDOFF.md": HANDOFF}
    start.update(files)
    repo.commit("Set up", start, ago=ago)
    if not repo.git("branch", "--list", "main"):
        repo.git("branch", "main")
