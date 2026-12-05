"""The arranging shelves in the front room, as content (docs/decisions/counter.md, "A shelf is put in order in page
state; its clue is the server's"). Format, in `front/shelves.json` (an optional content kind; without it there is no
shelf):

```
shelves:  {"shelves": [shelf, ...] (at least 1), "source"}
shelf:    {"id", "name": what the sheet calls it, "jars": [jar, ...] (at least 3, in the shelf's own order),
           "start": [int, ...] (how the shelf is found: the jar standing at place i is jars[start[i]]),
           "clue"?: [line id, ...] (what putting it in order shows; default: nothing), "source"}
jar:      {"id", "label": the name on its label, "icon": the jar's sprite in the cut set's `icons` kind}
```

A shelf or jar id repeated is `duplicate_id`; `start` that is not each jar's index once is `not_a_permutation`, and
one that is already the shelf's order is `in_order`. That the clue's lines exist is checked across kinds
(`content/checks.py`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import Fault, at, faults_as, listed, obj, text, texts, unique
from ..error import ContentFormatError, source


@dataclass(frozen=True)
class Jar:
    id: str
    label: str
    icon: str


@dataclass(frozen=True)
class Shelf:
    id: str
    name: str
    jars: tuple[Jar, ...]
    """In the shelf's own order: jars[k] belongs at place k."""
    start: tuple[int, ...]
    clue: tuple[str, ...]
    source: str


def _jar(data: Any, where: str) -> Jar:
    o = obj(data, where, ("id", "label", "icon"))
    return Jar(text(o["id"], at(where, "id")), text(o["label"], at(where, "label")), text(o["icon"], at(where, "icon")))


def _start(data: Any, where: str, jars: int) -> tuple[int, ...]:
    places = listed(data, where)
    if sorted(p if type(p) is int else -1 for p in places) != list(range(jars)):
        raise Fault(where, "not_a_permutation")
    if places == list(range(jars)):
        raise Fault(where, "in_order")
    return tuple(places)


def _shelf(data: Any, where: str) -> Shelf:
    o = obj(data, where, ("id", "name", "jars", "start", "source"), ("clue",))
    jw = at(where, "jars")
    jars = tuple(_jar(j, f"{jw}[{i}]") for i, j in enumerate(listed(o["jars"], jw, 3)))
    unique([j.id for j in jars], jw)
    clue = texts(o["clue"], at(where, "clue"), 1) if "clue" in o else ()
    return Shelf(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")), jars,
                 _start(o["start"], at(where, "start"), len(jars)), clue, source(o, where))


@faults_as(ContentFormatError)
def shelves_from_data(data: Any, where: str = "") -> tuple[Shelf, ...]:
    o = obj(data, where, ("shelves", "source"))
    sw = at(where, "shelves")
    shelves = tuple(_shelf(s, f"{sw}[{i}]") for i, s in enumerate(listed(o["shelves"], sw, 1)))
    unique([s.id for s in shelves], sw)
    source(o, where)
    return shelves
