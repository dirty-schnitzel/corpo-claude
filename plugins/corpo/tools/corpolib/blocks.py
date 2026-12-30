"""The status block: the first lines of a plan (PLAN-<topic>.md) or an area (AREA-<topic>.md), kept true by its
manager and read by programs. This module turns the text into fields and says what does not have the agreed shape.
"""
from __future__ import annotations

import datetime
import re
from typing import Dict, List, NamedTuple, Optional

from .markdown import fenced

PLAN_FIELDS = ("Plan", "Home", "Updated", "Now", "Running", "Waiting on the user", "Blocked by", "Needs", "Next",
               "Code", "Touches other plans", "Done")
AREA_FIELDS = ("Area", "Home", "Updated", "Owns", "Now", "Running", "Waiting on the user", "Blocked by", "Needs",
               "Next", "Touches plans", "Last round")
PLAN_STATES = ("PROPOSED", "APPROVED", "DONE")
AREA_STATES = ("ACTIVE", "QUIET", "RETIRED")
FINISHED = ("DONE", "RETIRED")
DATED = ("APPROVED", "DONE", "RETIRED")
FILE_NAME = re.compile(r"(PLAN|AREA)-.+\.md\Z")
FIELD = re.compile(r"^- \*\*([^*]+?):\*\*[ \t]*(.*)$")
DAY = re.compile(r"\d{4}-\d\d-\d\d")
TICKED = re.compile(r"`([^`]+)`")
NOBODY = re.compile(r"\W*(nobody|no one|none|nothing)\b", re.I)


class Block(NamedTuple):
    text: str                                   # from the opening marker to the closing one, both included
    fields: Dict[str, str]
    is_area: bool
    topic: str
    state: Optional[str]                        # one of the states, None when it names none of them
    home: Optional[str]                         # the branch that holds the live copy
    updated: Optional[datetime.datetime]
    faults: List[str]                           # what does not have the agreed shape

    @property
    def finished(self) -> bool:
        return self.state in FINISHED

    def paths(self) -> List[str]:
        """The paths and globs of the line that says where the work is: a plan's Code, an area's Owns."""
        return [p for p in TICKED.findall(self.fields.get("Owns" if self.is_area else "Code", "")) if p.strip()]

    def runs(self) -> bool:
        line = self.fields.get("Running", "")
        return bool(line) and not NOBODY.match(line)


def is_plan_file(name: str) -> bool:
    return bool(FILE_NAME.match(name))


def is_area_file(name: str) -> bool:
    return name.startswith("AREA-")


def find(text: str, name: str) -> Optional[Block]:
    """The first status block of the file `name`, None when it has none. Markers in a code block do not count."""
    lines = text.split("\n")
    inside = fenced([line.encode("utf-8", "replace") for line in lines])
    start = next((i for i, line in enumerate(lines) if line.startswith("<!-- status") and not inside[i]), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("<!-- /status")), None)
    faults = []
    if end is None:                             # take the list that follows, so that the rest can still be read
        faults.append("the closing line `<!-- /status -->` is missing")
        end = start
        while end + 1 < len(lines) and (end - start < 2 or lines[end + 1].startswith(("- **", "  "))):
            end += 1
    body = lines[start:end + 1]
    fields: Dict[str, str] = {}
    last = None
    for line in body[1:]:
        m = FIELD.match(line)
        if m:
            last = m.group(1).strip()
            if last in fields:
                faults.append(f'the field "{last}" is there twice')
            else:
                fields[last] = m.group(2).strip()
        elif last and line.startswith("  ") and line.strip():        # a long line that an editor wrapped
            fields[last] += " " + line.strip()

    is_area = is_area_file(name)
    wanted, states = (AREA_FIELDS, AREA_STATES) if is_area else (PLAN_FIELDS, PLAN_STATES)
    faults += [f'the field "{field}" is missing' for field in wanted if field not in fields]
    faults += [f'the field "{field}" is empty (write "nothing" or "nobody")'
               for field in wanted if field in fields and not fields[field]]

    headline = fields.get(wanted[0], "")
    m = re.search(r"\s[-\u2013\u2014]\s+(" + "|".join(states) + r")\b(.*)", headline, re.I)
    state = m.group(1).upper() if m else None
    topic = headline[:m.start()].strip() if m else headline.strip()
    if headline and not state:
        faults.append(f'the "{wanted[0]}" line names no known state; it ends in " - " and one of {", ".join(states)}')
    if state in DATED and not DAY.search(m.group(2)):
        faults.append(f'the "{wanted[0]}" line says {state} without the date (YYYY-MM-DD)')

    home_line = fields.get("Home", "")
    ticked = TICKED.findall(home_line)
    word = re.match(r"[\w./-]+", home_line)
    home = ticked[0].strip() if ticked else word.group(0) if word else None
    if home_line and not ticked:
        faults.append('the "Home" line does not name its branch in backticks')

    updated = None
    m = re.search(r"(\d{4}-\d\d-\d\d)(?:[ T]+(\d\d:\d\d))?", fields.get("Updated", ""))
    if m:
        try:
            updated = datetime.datetime.strptime(f"{m.group(1)} {m.group(2) or '00:00'}", "%Y-%m-%d %H:%M")
        except ValueError:
            pass
    if fields.get("Updated") and not updated:
        faults.append('the "Updated" line has no date and time (YYYY-MM-DD HH:MM)')
    return Block("\n".join(body), fields, is_area, topic, state, home, updated, faults)


def looks_finished(text: str) -> bool:
    """A plan without a block that says at its top that it is over: DONE in its first heading or a status line."""
    lines = [line for line in text.split("\n")[:25] if line.strip()]
    title = next((line for line in lines if line.startswith("#")), "")
    said = [title] + [line for line in lines if re.match(r"[\W_]*(status|state)\b", line, re.I)]
    return any(re.search(r"\b(DONE|RETIRED|CLOSED|FINISHED)\b", line) for line in said)
