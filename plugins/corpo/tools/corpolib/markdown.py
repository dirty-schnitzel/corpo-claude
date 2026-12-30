"""The little Markdown these tools need: which lines lie inside a code block, and which are headings."""
from __future__ import annotations

import re
from typing import Dict, List

_FENCE = re.compile(rb"^ {0,3}(`{3,}|~{3,})(.*)$", re.S)
_HEADING = re.compile(rb"^(#{1,6})\s")


def fenced(lines: List[bytes]) -> List[bool]:
    """For each line, whether it belongs to a fenced code block (the fences themselves included)."""
    out, open_with = [], b""
    for line in lines:
        m = _FENCE.match(line)
        if open_with:
            out.append(True)
            if m and m.group(1).startswith(open_with) and not m.group(2).strip():
                open_with = b""
        elif m and not (m.group(1).startswith(b"`") and b"`" in m.group(2)):
            out.append(True)
            open_with = m.group(1)
        else:
            out.append(False)
    return out


def headings(lines: List[bytes]) -> Dict[int, int]:
    """{line index: level} of the real headings: a '#' line inside a code block is not one."""
    inside = fenced(lines)
    return {i: len(m.group(1)) for i, line in enumerate(lines)
            if not inside[i] for m in [_HEADING.match(line)] if m}
