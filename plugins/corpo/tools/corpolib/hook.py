"""The offer to set a project up for corpo, made by Claude in a session that starts in a repository without it.

`corpo hook session-start` is run by Claude Code (hooks/hooks.json) with a JSON object on standard input. It prints
the hook's JSON answer, or nothing. It stays silent when

  - the session is not one that a person just opened in a terminal: `source` is not "startup", or
    CLAUDE_CODE_ENTRYPOINT is set and not "cli" (`claude -p`, an editor, an SDK);
    CORPO_HOOK_TEST=1 lifts the second rule, so that the offer can be tried with `claude -p`;
  - the folder is not in a git repository;
  - the project is set up: `corpo config` finds settings, or a local branch has a .claude/corpo.json that is not merged.
    One that lies only on a fetched branch, such as `ab/dev`, is a colleague's and does not count;
  - the user answered "never" here, or was already asked here today;
  - anything at all goes wrong, a damaged state file included: a hook must not disturb a session.

It never talks to the network, also not in a partial clone, where git itself would fetch what is missing: what cannot be
read then counts as absent. What was answered is kept in `offers.json` in the plugin's data folder, by repository
(the folder of git's own data, which all worktrees of a repository share).

`corpo hook never` stops the offer in this repository, `reset` forgets the answer, `status` tells what is kept. Claude's
shell does not know the plugin's data folder, so the offer hands Claude a command with --data in it. Without --data these
three use `corpo/offers.json` in the user's Claude Code folder, which the hook reads as well.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import shlex
import sys
import tempfile
from typing import List, NamedTuple, Optional

from .config import load
from .gitio import CannotRun, Git, config_folder, folder_key

NAME = "offers.json"
START = 'claude --model opus --effort high "/corpo:init"'


class Repository(NamedTuple):
    top: str            # the checkout's top folder
    key: str            # git's own folder, one spelling for all worktrees


def repository(folder) -> Optional[Repository]:
    found = Git(folder).lines("rev-parse", "--show-toplevel", "--git-common-dir")
    if len(found) != 2:
        return None
    return Repository(found[0], folder_key(os.path.join(folder, found[1])))


def is_set_up(repo: Repository) -> bool:
    settings = load(repo.top)
    return bool(settings.source or settings.unmerged or settings.rivals)


# ---- what was answered

def own_file() -> str:
    """The state file used when no data folder is given."""
    return os.path.join(config_folder(), "corpo", NAME)


def files(data: Optional[str]) -> List[str]:
    """Every state file that may hold an answer: the given data folder's and the common one."""
    given = [os.path.join(data, NAME)] if data else sorted(
        glob.glob(os.path.join(glob.escape(config_folder()), "plugins", "data", "corpo*", NAME)))
    return [path.replace(os.sep, "/") for path in dict.fromkeys(given + [own_file()])]


def read(path: str) -> dict:
    """{repository: {"answer": "never", "offered": "2026-03-15"}}; ValueError when the file is damaged."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        kept = json.load(f)
    held = kept.get("repositories") if isinstance(kept, dict) else None
    if not isinstance(held, dict) or not all(isinstance(v, dict) for v in held.values()):
        raise ValueError("not the state this program writes")
    return held


def write(path: str, held: dict) -> None:
    """Whole or not at all: another session may read the file at this moment."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=NAME, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"version": 1, "repositories": held}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


# ---- the hook

def offer(repo: Repository, data: str) -> dict:
    never = f"corpo hook never --project {shlex.quote(repo.top)} --data {shlex.quote(data)}"
    context = f"""\
The corpo plugin is installed, and this project ({repo.top}) is not set up for it. corpo is a way of working in which a
plan, its manager, its executors and a director are separate Claude Code sessions that share their state in files.
If the user's first message is /corpo:init, this session is the setup: forget this note.

Do what the user asks first, as you would without this note. At the end of your first reply, offer the setup in one or
two sentences: it looks at the project, asks a few questions and proposes what fits, which may be nothing; it writes
nothing before the user agrees. It runs in a session of its own, started in a new terminal in this folder with
    {START}
Mention that they can answer "not in this project". Do not start the setup yourself, and do not bring it up again in
this session.

If the user says that they do not want it in this project, run exactly
    {never}
and then tell them that corpo will not ask here again."""
    return {"systemMessage": f"corpo: this project is not set up for it. To set it up, run in a new terminal here: {START}",
            "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}


def session_start(text: str, env, today: Optional[str] = None) -> Optional[dict]:
    """The hook's answer to the JSON it was given, or None for silence. The offer is only made after the day was
    written down: an offer that cannot be remembered would come back in every session."""
    given = json.loads(text)
    if given.get("source") != "startup":
        return None
    if env.get("CLAUDE_CODE_ENTRYPOINT", "cli") != "cli" and env.get("CORPO_HOOK_TEST") != "1":
        return None
    repo = repository(given.get("cwd") or os.getcwd())
    if not repo:
        return None
    data = (env.get("CLAUDE_PLUGIN_DATA") or os.path.dirname(own_file())).replace("\\", "/")
    today = today or datetime.date.today().isoformat()
    kept = {path: read(path) for path in files(data)}
    for held in kept.values():
        entry = held.get(repo.key, {})
        if entry.get("answer") == "never" or entry.get("offered") == today:
            return None
    if is_set_up(repo):
        return None
    path = files(data)[0]
    kept[path].setdefault(repo.key, {})["offered"] = today
    write(path, kept[path])
    return offer(repo, data)


# ---- the user's answer

def answer(what: str, repo: Repository, data: Optional[str]) -> str:
    paths, lines = files(data), []
    target = paths[0] if data else paths[-1]
    if what == "status":
        lines.append(f"This project is {'set up' if is_set_up(repo) else 'not set up'} for corpo.")
        for path in paths:
            try:
                entry = read(path).get(repo.key)
            except (OSError, ValueError):
                lines.append(f"{path} is damaged, so no offer is made anywhere. `corpo hook reset` starts it anew.")
                continue
            if entry:
                lines.append(f"{path}: " + ("the answer was \"never\"" if entry.get("answer") == "never" else
                                            "no answer") + f", last offered {entry.get('offered', 'never')}")
        return "\n".join(lines if len(lines) > 1 else lines + ["The setup was never offered here."])
    for path in paths:
        try:
            held = read(path)
        except ValueError:
            held = {}                                   # damaged: this answer starts it anew
        except OSError as e:
            raise CannotRun(f"{path} cannot be read: {e.strerror}") from None
        if what == "never" and path == target:
            held.setdefault(repo.key, {})["answer"] = "never"
        elif what == "reset" and os.path.exists(path):
            held.pop(repo.key, None)
        else:
            continue
        try:
            write(path, held)
        except OSError as e:
            raise CannotRun(f"{path} cannot be written: {e.strerror}") from None
    return ("corpo will not offer its setup in this project again. `corpo hook reset` takes this back." if what == "never"
            else "The answer for this project is forgotten: the next session offers the setup, if it is not set up.")


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="corpo hook", description="The offer to set a project up for corpo.")
    ap.add_argument("what", choices=("session-start", "never", "reset", "status"),
                    help="session-start: run by Claude Code, reads the hook's JSON; never: do not offer it in this "
                    "project again; reset: forget the answer and the last offer; status: what is kept")
    ap.add_argument("--data", metavar="FOLDER", help="the plugin's data folder, where the answers are kept")
    ap.add_argument("--project", metavar="FOLDER", help="the project's folder (default: the current one)")
    args = ap.parse_args(argv)
    if args.what == "session-start":
        # The second one is for a git older than 2.44, which does not know the first.
        os.environ.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="none")
        try:
            out = session_start(sys.stdin.buffer.read().decode("utf-8-sig"), os.environ)
        except Exception:                               # the one place that hides every error, on purpose
            return 0
        if out:
            print(json.dumps(out, ensure_ascii=True))
        return 0
    repo = repository(args.project or os.getcwd())
    if not repo:
        raise CannotRun("this folder is not inside a git repository's checkout")
    print(answer(args.what, repo, args.data))
    return 0
