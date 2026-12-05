"""The Assessor as content (docs/decisions/marsh.md, "The Assessor reads the chalk"): the calendar event he comes on,
his stages, each a Type Object whose fields say what a visit at that stage does, Wat's warning and the village's signs.
Format, in `assessor.json` (an optional content kind; without it nobody comes):

```
assessor: {"visits_on": calendar event id, "stages": [stage, ...] (at least 1, `level` rising),
           "warning"?: scene id (the day before a visit at `warning_from` or higher; the scene's own `when` decides
           who warns), "warning_from"?: stage id (default the first stage),
           "signs": [sign, ...], "source"}
stage:    {"id", "name": str (what a visit at this stage does, as the page says it after "Cobb"),
           "label": str (one or two plain words for it, where the page has no room for the name),
           "level": int >= 1 (the fewest stages up the ladder he must stand), "scene": scene id (his visit,
           riding along on a played visit day; its lines are what the state's block quotes),
           "book_away_days"?: int (Ebba's recipe book goes to the county for this many days),
           "seal_nights"?: int (the back room is sealed for this many nights, from the visit's own), "source"}
sign:     {"id", "from": stage id (shown while he stands at that stage or higher), "line": line id,
           "label": str (a few words for beside the chalk: display text only), "source"}
```

Ids are unique per list (`duplicate_id`); a `level` not above the stage before is `bad_value`; a `warning_from` naming no
stage is `unknown_id`. What the ids name is
checked across kinds (`content/checks.py`). The numbers are placeholders under #64."""

from dataclasses import dataclass, fields
from typing import Any

from ..fields import Fault, at, count, faults_as, listed, obj, text, unique
from .error import ContentFormatError, source


TELLING = frozenset({"id", "name", "label", "level", "scene", "source"})
"""The `Stage` fields that only say what the page shows or where the stage sits; every other field is an effect."""


@dataclass(frozen=True)
class Stage:
    id: str
    name: str
    """Display text only."""
    label: str
    """One or two plain words for the stage, for the day strip's chalk line: display text only."""
    level: int
    """The fewest steps up the ladder (`marsh/assessor.py`) this stage needs."""
    scene: str
    source: str
    book_away_days: int = 0
    """Days Ebba's recipe book is away from a visit at this stage; 0: it stays."""
    seal_nights: int = 0
    """Nights the back room is sealed from a visit at this stage, its own night first; 0: none."""

    @property
    def has_effect(self) -> bool:
        """Whether a visit at this stage does anything beyond the telling: any field outside `TELLING` is an effect."""
        return any(getattr(self, f.name) for f in fields(self) if f.name not in TELLING)


@dataclass(frozen=True)
class Sign:
    """A sign that the village is turning: shown beside the water mark while the Assessor stands at `start` or higher."""
    id: str
    start: str
    line: str
    label: str
    """A few words, shown beside the church door's chalk; the line says it in full."""
    source: str


@dataclass(frozen=True)
class Assessor:
    visits_on: str
    stages: tuple[Stage, ...]
    signs: tuple[Sign, ...]
    source: str
    warning: str | None = None
    warning_from: int = 1
    """The lowest `level` whose visit Wat warns of: the `warning_from` stage's."""


def _stage(data: Any, where: str) -> Stage:
    o = obj(data, where, ("id", "name", "label", "level", "scene", "source"), ("book_away_days", "seal_nights"))
    return Stage(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")), text(o["label"], at(where, "label")),
                 count(o["level"], at(where, "level")), text(o["scene"], at(where, "scene")),
                 source(o, where), count(o.get("book_away_days", 0), at(where, "book_away_days"), 0),
                 count(o.get("seal_nights", 0), at(where, "seal_nights"), 0))


def _sign(data: Any, where: str) -> Sign:
    o = obj(data, where, ("id", "from", "line", "label", "source"))
    return Sign(text(o["id"], at(where, "id")), text(o["from"], at(where, "from")), text(o["line"], at(where, "line")),
                text(o["label"], at(where, "label")), source(o, where))


@faults_as(ContentFormatError)
def assessor_from_data(data: Any, where: str = "") -> Assessor:
    o = obj(data, where, ("visits_on", "stages", "signs", "source"), ("warning", "warning_from"))
    sw, gw = at(where, "stages"), at(where, "signs")
    stages = tuple(_stage(s, f"{sw}[{i}]") for i, s in enumerate(listed(o["stages"], sw, 1)))
    signs = tuple(_sign(s, f"{gw}[{i}]") for i, s in enumerate(listed(o["signs"], gw)))
    unique([s.id for s in stages], sw)
    unique([s.id for s in signs], gw)
    for i in range(1, len(stages)):
        if stages[i].level <= stages[i - 1].level:
            raise Fault(f"{sw}[{i}].level", "bad_value")
    warning = text(o["warning"], at(where, "warning")) if "warning" in o else None
    fw = at(where, "warning_from")
    first = text(o["warning_from"], fw) if "warning_from" in o else stages[0].id
    level = next((s.level for s in stages if s.id == first), None)
    if level is None:
        raise Fault(fw, "unknown_id")
    return Assessor(text(o["visits_on"], at(where, "visits_on")), stages, signs, source(o, where), warning, level)
