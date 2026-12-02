"""Ebba's figure on the causeway as content (docs/decisions.md, "Ebba comes up the causeway with the forbidden work"):
the scenes that say where she stands when the window can't show her. Format, in `figure.json` (an optional content
kind; without it nothing is said):

```
figure:  {"reports": [report, ...] (at least 1), "at_step": scene id (the morning she reaches the back step
          and each played day's after, ahead of the beats), "passing": line id (the short line the skip and wait
          previews list while she stands there on days that pass unplayed), "gauge": scene id (optional: rides along
          right after any report, its own `when` saying when it is told), "source"}
report:  {"post": int >= 0 (the post she has reached; 0 is the back step), "scene": scene id (rides along once on a
          played day after she reaches it, unless a clear morning showed her there first), "source"}
```

A post repeated is `duplicate_id` at the repeat's `post`. What the ids name, and that every post is in the window's
range, is checked across kinds (`content/checks.py`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import Fault, at, count, faults_as, listed, obj, text
from ..error import ContentFormatError, source


@dataclass(frozen=True)
class Report:
    post: int
    scene: str
    source: str


@dataclass(frozen=True)
class Figure:
    reports: tuple[Report, ...]
    at_step: str
    passing: str
    source: str
    gauge: str | None = None
    """The scene that rides along right after any report; None for none."""

    def report(self, post: int) -> str | None:
        """The scene that reports `post`, or None when none does."""
        return next((r.scene for r in self.reports if r.post == post), None)


def _report(data: Any, where: str) -> Report:
    o = obj(data, where, ("post", "scene", "source"))
    return Report(count(o["post"], at(where, "post"), 0), text(o["scene"], at(where, "scene")), source(o, where))


@faults_as(ContentFormatError)
def figure_from_data(data: Any, where: str = "") -> Figure:
    o = obj(data, where, ("reports", "at_step", "passing", "source"), ("gauge",))
    rw = at(where, "reports")
    reports = tuple(_report(r, f"{rw}[{i}]") for i, r in enumerate(listed(o["reports"], rw, 1)))
    seen: set[int] = set()
    for i, r in enumerate(reports):
        if r.post in seen:
            raise Fault(f"{rw}[{i}].post", "duplicate_id")
        seen.add(r.post)
    gauge = text(o["gauge"], at(where, "gauge")) if "gauge" in o else None
    return Figure(reports, text(o["at_step"], at(where, "at_step")), text(o["passing"], at(where, "passing")), source(o, where),
                  gauge)
