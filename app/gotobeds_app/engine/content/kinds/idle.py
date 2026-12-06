"""What a done front-room slot closes on, as content (docs/decisions/days.md, "A slot with nothing more in it closes on
a vignette, and the odd one is off"): the vignettes Chance draws from, and how rare the off customer is. Format, in
`front/idle.json` (an optional content kind; without it a slot closes on nothing):

```
idle:      {"off_one_in": int >= 2 (one closing in every this many, in each run of that many, is an off one),
            "vignettes": [vignette, ...] (at least 1), "source"}
vignette:  {"id", "line": line id (what the slot closes on), "off"?: bool (default false: an ordinary one),
            "season"?: calendar season id (default: any season), "when"?: a `when`, "after"?: villager id, "source"}
```

A vignette with a `when` is not in the bags: a done slot closes on it, in place of a draw, while its `when` holds, it has
not been said, and (with `after`) a visit of that villager was played in the slot (`counter/idle.py`).

A vignette id repeated is `duplicate_id` at the repeat's `id`. What the ids name, and that every season has both kinds,
is checked across kinds (`content/checks.py`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import at, count, faults_as, flag, listed, obj, text, unique
from ..error import ContentFormatError, source
from ..model import When
from .when_data import when_from_data


@dataclass(frozen=True)
class Vignette:
    id: str
    line: str
    off: bool
    season: str | None
    """None: it is true in every season."""
    source: str
    when: When | None = None
    """Set: the vignette is a closing a slot takes in place of a draw while this holds, said once a save."""
    after: str | None = None
    """The villager whose visit the slot must have played for this closing, or None."""


@dataclass(frozen=True)
class Idle:
    off_one_in: int
    vignettes: tuple[Vignette, ...]
    source: str

    def pool(self, off: bool, season: str | None) -> tuple[Vignette, ...]:
        """The vignettes of that kind that can be said in `season` (None: a day no season covers), in content order."""
        return tuple(v for v in self.vignettes if v.when is None and v.off == off and v.season in (None, season))

    @property
    def closings(self) -> tuple[Vignette, ...]:
        """The vignettes with a `when`, in content order: the closings that come in place of a draw."""
        return tuple(v for v in self.vignettes if v.when is not None)


def _vignette(data: Any, where: str) -> Vignette:
    o = obj(data, where, ("id", "line", "source"), ("off", "season", "when", "after"))
    off = flag(o["off"], at(where, "off")) if "off" in o else False
    season = text(o["season"], at(where, "season")) if "season" in o else None
    when = when_from_data(o["when"], at(where, "when")) if "when" in o else None
    after = text(o["after"], at(where, "after")) if "after" in o else None
    return Vignette(text(o["id"], at(where, "id")), text(o["line"], at(where, "line")), off, season, source(o, where), when, after)


@faults_as(ContentFormatError)
def idle_from_data(data: Any, where: str = "") -> Idle:
    o = obj(data, where, ("off_one_in", "vignettes", "source"))
    vw = at(where, "vignettes")
    vignettes = tuple(_vignette(v, f"{vw}[{i}]") for i, v in enumerate(listed(o["vignettes"], vw, 1)))
    unique([v.id for v in vignettes], vw)
    return Idle(count(o["off_one_in"], at(where, "off_one_in"), 2), vignettes, source(o, where))
