"""What a done front-room slot closes on, as content (docs/decisions/days.md, "A slot with nothing more in it closes on
a vignette, and the odd one is off"): the vignettes Chance draws from, and how rare the off customer is. Format, in
`front/idle.json` (an optional content kind; without it a slot closes on nothing):

```
idle:      {"off_one_in": int >= 2 (one closing in every this many, in each run of that many, is an off one),
            "vignettes": [vignette, ...] (at least 1), "source",
            "warm"?: [vignette, ...] (at least 1; the bag a slot closes on when it or the one before it on the day played a
            heavy beat with no `aftermath`), "once"?: [vignette, ...] (each said once, at the first closing it can)}
vignette:  {"id", "line": line id (what the slot closes on), "off"?: bool (default false: an ordinary one),
            "season"?: calendar season id (default: any season),
            "from_day"?: int >= 2 (the bag holds it back before this game day), "slot"?: "morning" | "afternoon" (only a
            `once` one: the slot it is said in; `from_day` there is the first day it may be said), "calm"?: bool (only a `once`
            one: never straight after a heavy beat), "source"}
```

A vignette id repeated is `duplicate_id` at the repeat's `id`. What the ids name, and that every season has both kinds,
is checked across kinds (`content/checks.py`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import at, choice, count, faults_as, flag, listed, obj, text, unique
from ..error import ContentFormatError, source


@dataclass(frozen=True)
class Vignette:
    id: str
    line: str
    off: bool
    season: str | None
    """None: it is true in every season."""
    source: str
    from_day: int | None = None
    """A bag vignette: held back before this game day. A `once` one: the first day it may be said."""
    slot: str | None = None
    """A `once` vignette: the front-room slot it is said in; None for either."""
    calm: bool = False
    """A `once` vignette: never said straight after a heavy beat (the slot it concluded in, or the next of the day)."""


@dataclass(frozen=True)
class Idle:
    off_one_in: int
    vignettes: tuple[Vignette, ...]
    source: str
    warm: tuple[Vignette, ...] = ()
    once: tuple[Vignette, ...] = ()

    def pool(self, off: bool, season: str | None, day: int | None = None) -> tuple[Vignette, ...]:
        """The vignettes of that kind that can be said in `season` (None: a day no season covers), in content order;
        with a `day`, without those held back until a later one."""
        return tuple(v for v in self.vignettes if v.off == off and v.season in (None, season)
                     and (day is None or v.from_day is None or day >= v.from_day))

    def held(self, season: str | None, day: int) -> int | None:
        """The first day a vignette of `season` that `day` holds back comes into the bag; None when `day` holds none back."""
        later = [v.from_day for v in self.vignettes if v.from_day is not None and day < v.from_day and v.season in (None, season)]
        return min(later) if later else None


def _vignette(data: Any, where: str) -> Vignette:
    o = obj(data, where, ("id", "line", "source"), ("off", "season", "from_day", "slot", "calm"))
    off = flag(o["off"], at(where, "off")) if "off" in o else False
    season = text(o["season"], at(where, "season")) if "season" in o else None
    return Vignette(text(o["id"], at(where, "id")), text(o["line"], at(where, "line")), off, season, source(o, where),
                    count(o["from_day"], at(where, "from_day"), 2) if "from_day" in o else None,
                    choice(o["slot"], at(where, "slot"), ("morning", "afternoon")) if "slot" in o else None,
                    flag(o["calm"], at(where, "calm")) if "calm" in o else False)


@faults_as(ContentFormatError)
def idle_from_data(data: Any, where: str = "") -> Idle:
    o = obj(data, where, ("off_one_in", "vignettes", "source"), ("warm", "once"))
    vw = at(where, "vignettes")
    vignettes = tuple(_vignette(v, f"{vw}[{i}]") for i, v in enumerate(listed(o["vignettes"], vw, 1)))
    warm = tuple(_vignette(v, f"{at(where, 'warm')}[{i}]") for i, v in enumerate(listed(o["warm"], at(where, "warm"), 1))) if "warm" in o else ()
    once = tuple(_vignette(v, f"{at(where, 'once')}[{i}]") for i, v in enumerate(listed(o["once"], at(where, "once"), 1))) if "once" in o else ()
    unique([v.id for v in (*vignettes, *warm, *once)], vw)
    return Idle(count(o["off_one_in"], at(where, "off_one_in"), 2), vignettes, source(o, where), warm, once)
