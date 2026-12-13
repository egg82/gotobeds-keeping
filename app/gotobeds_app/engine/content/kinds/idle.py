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
            "from_day"?: int >= 2 (the bag holds it back before this game day),
            "to_day"?: int >= its `from_day`, else 1 (the bag drops it after this game day), "slot"?: "morning" | "afternoon" (only a
            `once` one: the slot it is said in; `from_day` there is the first day it may be said), "calm"?: bool (only a `once`
            one: never straight after a heavy beat), "when"?: a `when` (a closing: outside the bags, said once a save while it
            holds), "after"?: villager id (a closing: only after that villager's visit in the slot),
            "names"?: int >= 1 (the line saying the name written on that line of Ebba's list, said by the
            command that writes it, never at a closing; with `when`), "moves"?: line id
            (with `names`: a sentence read on after the line while `hold` `forecast` is `ahead`), "source"}
```

A vignette with a `when` is not in the bags: a done slot closes on it, in place of a draw, while its `when` holds, it has
not been said, and (with `after`) a visit of that villager was played in the slot (`counter/idle.py`).

A vignette id repeated is `duplicate_id` at the repeat's `id`. What the ids name, and that every season has both kinds,
is checked across kinds (`content/checks.py`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import at, choice, count, faults_as, flag, listed, obj, text, unique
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
    from_day: int | None = None
    """A bag vignette: held back before this game day. A `once` one: the first day it may be said."""
    to_day: int | None = None
    """A bag vignette: dropped after this game day."""
    slot: str | None = None
    """A `once` vignette: the front-room slot it is said in; None for either."""
    calm: bool = False
    """A `once` vignette: never said straight after a heavy beat (the slot it concluded in, or the next of the day)."""
    when: When | None = None
    """Set: the vignette is a closing a slot takes, after the warm line and before a `once` one, while this holds."""
    after: str | None = None
    """A closing: the villager whose visit the slot must have played, or None."""
    names: int | None = None
    """A line on Ebba's list: it says the name on that line, the `names`th written (`standing/blank_list.py`), its full name
    filling the line's `name` span. No slot closes on it: the command that writes the name says it
    (`api/views/ebba/list_line.py`)."""
    moves: str | None = None
    """A line on Ebba's list: the line, one sentence, read on after the writing line while the coming Saturday moves only
    because of that name (`hold` `forecast`, `ahead`)."""


@dataclass(frozen=True)
class Idle:
    off_one_in: int
    vignettes: tuple[Vignette, ...]
    source: str
    warm: tuple[Vignette, ...] = ()
    once: tuple[Vignette, ...] = ()

    def pool(self, off: bool, season: str | None, day: int | None = None) -> tuple[Vignette, ...]:
        """The bag vignettes of that kind that can be said in `season` (None: a day no season covers), in content order;
        with a `day`, only those whose window holds it."""
        return tuple(v for v in self.vignettes if v.when is None and v.off == off and v.season in (None, season)
                     and (day is None or ((v.from_day is None or day >= v.from_day) and (v.to_day is None or day <= v.to_day))))

    @property
    def closings(self) -> tuple[Vignette, ...]:
        """The vignettes with a `when`, in content order: the closings that come in place of a draw."""
        return tuple(v for v in self.vignettes if v.when is not None)


def _vignette(data: Any, where: str) -> Vignette:
    o = obj(data, where, ("id", "line", "source"), ("off", "season", "from_day", "to_day", "slot", "calm", "when", "after", "names", "moves"))
    off = flag(o["off"], at(where, "off")) if "off" in o else False
    season = text(o["season"], at(where, "season")) if "season" in o else None
    from_day = count(o["from_day"], at(where, "from_day"), 2) if "from_day" in o else None
    return Vignette(text(o["id"], at(where, "id")), text(o["line"], at(where, "line")), off, season, source(o, where), from_day,
                    count(o["to_day"], at(where, "to_day"), from_day or 1) if "to_day" in o else None,
                    choice(o["slot"], at(where, "slot"), ("morning", "afternoon")) if "slot" in o else None,
                    flag(o["calm"], at(where, "calm")) if "calm" in o else False,
                    when_from_data(o["when"], at(where, "when")) if "when" in o else None,
                    text(o["after"], at(where, "after")) if "after" in o else None,
                    count(o["names"], at(where, "names"), 1) if "names" in o else None,
                    text(o["moves"], at(where, "moves")) if "moves" in o else None)


@faults_as(ContentFormatError)
def idle_from_data(data: Any, where: str = "") -> Idle:
    o = obj(data, where, ("off_one_in", "vignettes", "source"), ("warm", "once"))
    vw = at(where, "vignettes")
    vignettes = tuple(_vignette(v, f"{vw}[{i}]") for i, v in enumerate(listed(o["vignettes"], vw, 1)))
    warm = tuple(_vignette(v, f"{at(where, 'warm')}[{i}]") for i, v in enumerate(listed(o["warm"], at(where, "warm"), 1))) if "warm" in o else ()
    once = tuple(_vignette(v, f"{at(where, 'once')}[{i}]") for i, v in enumerate(listed(o["once"], at(where, "once"), 1))) if "once" in o else ()
    unique([v.id for v in (*vignettes, *warm, *once)], vw)
    return Idle(count(o["off_one_in"], at(where, "off_one_in"), 2), vignettes, source(o, where), warm, once)
