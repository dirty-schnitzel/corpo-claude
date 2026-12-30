"""How this project's Claude Code sessions use their context: totals only.

Claude Code keeps a transcript of every session on this computer, in a folder per project under its config folder. This
reads the transcripts of the sessions that were started in this repository's folders (its worktrees included) and prints
sums and medians: no text of a conversation, no name of a session, no path.

"Context" is what one request sends to the model: everything the session has read and said so far. Every step of a
session is one request, so a long session sends its whole context again hundreds of times. That is why the workflow
prefers several short sessions that read a short handoff, and these numbers show whether that happens.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import glob
import json
import os
import re
import statistics

from .gitio import Git, config_folder, folder_key, top_folder

HANDOFF = re.compile(r"\bread\b.{0,40}\bhandoff\b|@?\bHANDOFF\.md\b", re.I | re.S)
ROLE = re.compile(r"<command-name>/?corpo:([a-z-]+)</command-name>|\A\s*/corpo:([a-z-]+)")
INLINE = re.compile(r"\b(?:python[\d.]*|py|node|ruby|perl)(?:\.exe)?[\"']?(?: +-[\w.]+)* +-[ce]\b"
                    r"|\b(?:python[\d.]*|py)(?:\.exe)?[\"']?(?: +-\w+)* +(?:- +)?<<", re.I)


def project_roots(folder):
    """The folders whose sessions belong to this repository: the main checkout and every worktree."""
    listed = Git(folder).lines("worktree", "list", "--porcelain")
    return [line[len("worktree "):] for line in listed if line.startswith("worktree ")] or [top_folder(folder)]


def transcripts(roots):
    """The transcript files that may belong to these folders. Claude Code names a project's folder after its path,
    with a hyphen for every character that is not a letter or digit; a worktree made since and removed is found by the
    main checkout's name in front. `belongs` settles what is really ours."""
    found = set()
    for root in roots:
        for spelling in {os.path.normpath(root), os.path.realpath(root)}:
            name = re.sub(r"[^A-Za-z0-9]", "-", spelling)[:180]       # very long names are cut by Claude Code
            pattern = os.path.join(glob.escape(os.path.join(config_folder(), "projects", name)) + "*", "*.jsonl")
            found.update(glob.glob(pattern))
    return sorted(found)


def belongs(cwd, roots) -> bool:
    key = folder_key(cwd)
    return any(key == root or key.startswith(root + "/") for root in roots)


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(str(b.get("text", "")) for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def read_session(path) -> dict:
    """One transcript as numbers. Its lines are JSON objects of many kinds; the keys' order is not relied on."""
    s = {"requests": {}, "first": None, "cwd": None, "handoff": False, "role": None, "prompted": False,
         "compactions": 0, "tools": collections.Counter(), "shell": 0, "inline": 0}
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, line in enumerate(f):
            if '"message"' not in line and '"compact_boundary"' not in line:     # bookkeeping, some of it huge
                continue
            try:
                o = json.loads(line)
            except ValueError:                              # such as the last line of a session that is running
                continue
            if not isinstance(o, dict) or o.get("isSidechain"):                 # a subagent's own steps
                continue
            kind, msg = o.get("type"), o.get("message")
            msg = msg if isinstance(msg, dict) else {}
            if kind not in ("system", "user", "assistant"):
                continue
            s["first"] = s["first"] or o.get("timestamp")
            s["cwd"] = s["cwd"] or o.get("cwd")
            if kind == "system":
                s["compactions"] += o.get("subtype") == "compact_boundary"
            elif kind == "user" and not o.get("isMeta") and not s["prompted"]:
                said = text_of(msg.get("content"))
                plain = re.sub(r"<([a-z-]+)>.*?</\1>", "", said, flags=re.S).strip()
                role = ROLE.search(said)
                if plain or role:
                    s["prompted"] = True
                    s["handoff"] = bool(HANDOFF.search(plain[:400]))
                    s["role"] = (role.group(1) or role.group(2)) if role else None
            elif kind == "assistant" and msg.get("model") != "<synthetic>":
                usage = msg.get("usage") if isinstance(msg.get("usage"), dict) else {}
                size = sum(usage.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                                       "cache_creation_input_tokens"))
                if size:            # an answer is written as one line per part, all with the same id and usage
                    s["requests"][msg.get("id") or number] = size
                content = msg.get("content")
                for block in content if isinstance(content, list) else []:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        name = str(block.get("name", "?"))
                        s["tools"][name] += 1
                        if name in ("Bash", "PowerShell"):
                            s["shell"] += 1
                            given = block.get("input")
                            command = str(given.get("command", "")) if isinstance(given, dict) else ""
                            s["inline"] += bool(INLINE.search(command))
    s["sizes"] = list(s["requests"].values())
    return s


def report(sessions) -> str:
    sizes = [size for s in sessions for size in s["sizes"]]
    total = sum(sizes)
    largest = sorted((sum(s["sizes"]) for s in sessions), reverse=True)
    top = max(1, len(sessions) // 6)
    tools = sum((s["tools"] for s in sessions), collections.Counter())
    shell = sum(s["shell"] for s in sessions)
    days = sorted((s["first"] or "")[:10] for s in sessions)
    roles = collections.Counter(s["role"] for s in sessions if s["role"])
    lines = [
        f"sessions: {len(sessions)} ({days[0]} .. {days[-1]})",
        f"requests (steps): {len(sizes):,}",
        f"context per request: average {total / len(sizes) / 1000:.0f}k tokens, "
        f"median {statistics.median(sizes) / 1000:.0f}k",
        f"requests above 200k: {100 * sum(size > 200_000 for size in sizes) / len(sizes):.0f} %; "
        f"tokens that are the part above 200k: {100 * sum(max(0, size - 200_000) for size in sizes) / total:.0f} %",
        f"the largest {top} of the sessions (a sixth) hold {100 * sum(largest[:top]) / total:.0f} % of all tokens",
        f"a session's first request: median {statistics.median(s['sizes'][0] for s in sessions) / 1000:.0f}k tokens; "
        f"its 10th: {statistics.median(s['sizes'][min(9, len(s['sizes']) - 1)] for s in sessions) / 1000:.0f}k",
        f"sessions that opened by asking for the handoff: {sum(s['handoff'] for s in sessions)} of {len(sessions)}",
        "sessions that opened with a corpo skill: " + (", ".join(f"{role} {n}" for role, n in roles.most_common())
                                                       or "none"),
        f"compactions: {sum(s['compactions'] for s in sessions)}; "
        f"subagent calls: {tools['Agent'] + tools['Task']}; skill calls: {tools['Skill']}",
        f"shell calls: {shell:,}, of them inline scripts (python -c and the like): "
        f"{100 * sum(s['inline'] for s in sessions) / max(shell, 1):.0f} %",
    ]
    return "\n".join(lines)


def day(text: str) -> str:
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a day like 2026-03-15") from None


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="corpo stats", description="How this project's Claude Code sessions use their "
                                 "context: totals only, read from the transcripts on this computer.")
    ap.add_argument("--since", type=day, metavar="YYYY-MM-DD", help="only sessions begun on or after this day (UTC)")
    ap.add_argument("--until", type=day, metavar="YYYY-MM-DD", help="only sessions begun before this day (UTC)")
    args = ap.parse_args(argv)
    top_folder(os.getcwd())
    roots = project_roots(os.getcwd())
    keys = [folder_key(root) for root in roots]
    sessions = []
    for path in transcripts(roots):
        try:
            s = read_session(path)
        except OSError:
            continue
        begun = (s["first"] or "")[:10]
        if (s["sizes"] and s["cwd"] and belongs(s["cwd"], keys)
                and (not args.since or begun >= args.since) and (not args.until or begun < args.until)):
            sessions.append(s)
    print(report(sessions) if sessions else "no sessions of this project in that range")
    return 0
