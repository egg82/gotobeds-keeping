"""What a done front-room slot closes on, as content (docs/decisions.md, "A slot with nothing more in it closes on a
vignette, and the odd one is off"): the vignettes Chance draws from, and how rare the off customer is. Format, in
`front/idle.json` (an optional content kind; without it a slot closes on nothing):

```
idle:      {"off_one_in": int >= 2 (one closing in every this many, in each run of that many, is an off one),
            "vignettes": [vignette, ...] (at least 1), "source"}
vignette:  {"id", "line": line id (what the slot closes on), "place": one of `PLACES` (where in the shop it
            happens), "off"?: bool (default false: an ordinary one),
            "season"?: calendar season id (default: any season), "source"}
```

A vignette id repeated is `duplicate_id` at the repeat's `id`. What the ids name, and that every season has both kinds,
is checked across kinds (`content/checks.py`)."""

from dataclasses import dataclass
from typing import Any, Literal

from ...fields import at, choice, count, faults_as, flag, listed, obj, text, unique
from ..error import ContentFormatError, source


Place = Literal["window", "stove", "door", "shop"]
PLACES: tuple[Place, ...] = ("window", "stove", "door", "shop")
"""Where a wait's hour is spent: watching the street, by the stove, in the doorway, minding the shop."""
_PLACE: dict[str, Place] = {p: p for p in PLACES}


@dataclass(frozen=True)
class Vignette:
    id: str
    line: str
    place: Place
    """One of `PLACES`; the wait offered before it is drawn names it (`api/views/front.py`)."""
    off: bool
    season: str | None
    """None: it is true in every season."""
    source: str


@dataclass(frozen=True)
class Idle:
    off_one_in: int
    vignettes: tuple[Vignette, ...]
    source: str

    def pool(self, off: bool, season: str | None) -> tuple[Vignette, ...]:
        """The vignettes of that kind that can be said in `season` (None: a day no season covers), in content order."""
        return tuple(v for v in self.vignettes if v.off == off and v.season in (None, season))


def _vignette(data: Any, where: str) -> Vignette:
    o = obj(data, where, ("id", "line", "place", "source"), ("off", "season"))
    off = flag(o["off"], at(where, "off")) if "off" in o else False
    season = text(o["season"], at(where, "season")) if "season" in o else None
    return Vignette(text(o["id"], at(where, "id")), text(o["line"], at(where, "line")),
                    _PLACE[choice(o["place"], at(where, "place"), PLACES)], off, season, source(o, where))


@faults_as(ContentFormatError)
def idle_from_data(data: Any, where: str = "") -> Idle:
    o = obj(data, where, ("off_one_in", "vignettes", "source"))
    vw = at(where, "vignettes")
    vignettes = tuple(_vignette(v, f"{vw}[{i}]") for i, v in enumerate(listed(o["vignettes"], vw, 1)))
    unique([v.id for v in vignettes], vw)
    return Idle(count(o["off_one_in"], at(where, "off_one_in"), 2), vignettes, source(o, where))
