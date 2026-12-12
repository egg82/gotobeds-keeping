"""How the shop is introduced, as content (docs/decisions/teaching.md, "Every mechanic is pointed at once, the first
time it is needed"): one step per control or mechanic, in priority order, each pointing at one thing on screen and
saying one line in the shop's voice. Format, in `front/introductions.json` (an optional content kind; without it nothing
is introduced and nothing is greyed):

```
introductions: {"steps": [step, ...] (at least 1), "source"}
step:          {"id", "points_at": a vocabulary action id (app/client/src/actions/vocabulary.ts), "wall" (the notes
                on the counter's wall) or "end_done_slot" (End while the slot is done), "when": one of `WHEN`, "line": what the shop says, "greys"?: bool (default false:
                true for a control on the bar, drawn greyed until its step is done or skipped), "grey_line"?: what
                the greyed control says when tapped instead of `line` (default `line`; only with "greys"), "source"}
```

A step id repeated is `duplicate_id`, and so is a second step pointing at the same thing with the same `when`; a
`when` not in `WHEN` is `unknown_when`. What each `when` means is `counter/introduce.py`'s; that each `points_at`
names a real action is the client's check (`app/client/test/actions/vocabulary.test.ts`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import Fault, at, faults_as, flag, listed, obj, text, unique
from ..error import ContentFormatError, source

WHEN = ("note_on_wall", "wait_offered", "want_makeable", "want_at_night", "night_work", "night_short", "quiet",
        "end_needed", "slot_passes")
"""The moments a step can wait for, each a field of the save's state (`counter/introduce.py`)."""
AT_NEED = ("note_on_wall", "wait_offered", "want_makeable", "night_work", "night_short", "slot_passes")
"""The moments when the thing a step points at is needed now: such a step shows even in a quiet moment another step has
used. The rest (`quiet`, `want_at_night`) are given ahead of need, one to a quiet moment."""


@dataclass(frozen=True)
class Introduction:
    id: str
    points_at: str
    when: str
    line: str
    greys: bool
    grey_line: str | None
    source: str

    @property
    def tapped(self) -> str:
        """What a greyed control says when tapped early."""
        return self.grey_line or self.line


def _step(data: Any, where: str) -> Introduction:
    o = obj(data, where, ("id", "points_at", "when", "line", "source"), ("greys", "grey_line"))
    when = text(o["when"], at(where, "when"))
    if when not in WHEN:
        raise Fault(at(where, "when"), "unknown_when")
    greys = flag(o["greys"], at(where, "greys")) if "greys" in o else False
    grey_line = text(o["grey_line"], at(where, "grey_line")) if "grey_line" in o else None
    if grey_line is not None and not greys:
        raise Fault(at(where, "grey_line"), "grey_line_without_greys")
    return Introduction(text(o["id"], at(where, "id")), text(o["points_at"], at(where, "points_at")), when,
                        text(o["line"], at(where, "line")), greys, grey_line, source(o, where))


@faults_as(ContentFormatError)
def introductions_from_data(data: Any, where: str = "") -> tuple[Introduction, ...]:
    o = obj(data, where, ("steps", "source"))
    sw = at(where, "steps")
    steps = tuple(_step(s, f"{sw}[{i}]") for i, s in enumerate(listed(o["steps"], sw, 1)))
    unique([s.id for s in steps], sw)
    unique([f"{s.points_at} {s.when}" for s in steps], sw)
    source(o, where)
    return steps
