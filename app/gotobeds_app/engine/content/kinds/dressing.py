"""The room's dressing, as content (docs/decisions/presentation.md, "The room changes with the story"): for each place in
the front room and the back room, the piece standing there, keyed on the save's state through a `when`, never on text.
Format, in `room/dressing.json` (an optional content kind; without it the room is never dressed):

```
dressing: {"places": [place, ...] (at least 1), "source"}
place:    {"id": the place the page draws (`"corner.chair"`), "options": [option, ...] (at least 1)}
option:   {"prop": a piece's id, or null for nothing, "when"?: a `when`, "reason"?: why it changes (for authors only)}
```

The first option whose `when` holds is the piece shown; every option but the last has a `when` and the last has none,
so a place always shows something, or nothing on purpose. A `when` missing from a middle option is `missing_field` at
its `when`; one on the last is `unknown_field` there; a place id repeated is `duplicate_id`. What the `when`s name is
checked across kinds (`content/dressing/checks.py`); which piece an id draws is the page's."""

from dataclasses import dataclass
from typing import Any

from ...fields import Fault, at, faults_as, listed, obj, text, unique
from ..error import ContentFormatError, source
from ..model import When
from .when_data import when_from_data


@dataclass(frozen=True)
class Option:
    prop: str | None
    """None: the place shows nothing."""
    when: When | None
    """None only on a place's last option."""


@dataclass(frozen=True)
class Place:
    id: str
    options: tuple[Option, ...]


@dataclass(frozen=True)
class Dressing:
    places: tuple[Place, ...]
    source: str


def _option(data: Any, where: str, last: bool) -> Option:
    o = obj(data, where, ("prop",), ("when", "reason"))
    if last and "when" in o:
        raise Fault(at(where, "when"), "unknown_field")
    if not last and "when" not in o:
        raise Fault(at(where, "when"), "missing_field")
    if "reason" in o:
        text(o["reason"], at(where, "reason"))
    prop = None if o["prop"] is None else text(o["prop"], at(where, "prop"))
    return Option(prop, when_from_data(o["when"], at(where, "when")) if "when" in o else None)


def _place(data: Any, where: str) -> Place:
    o = obj(data, where, ("id", "options"))
    ow = at(where, "options")
    found = listed(o["options"], ow, 1)
    return Place(text(o["id"], at(where, "id")),
                 tuple(_option(x, f"{ow}[{j}]", j == len(found) - 1) for j, x in enumerate(found)))


@faults_as(ContentFormatError)
def dressing_from_data(data: Any, where: str = "dressing") -> Dressing:
    o = obj(data, where, ("places", "source"))
    pw = at(where, "places")
    places = tuple(_place(p, f"{pw}[{i}]") for i, p in enumerate(listed(o["places"], pw, 1)))
    unique([p.id for p in places], pw)
    return Dressing(places, source(o, where))
