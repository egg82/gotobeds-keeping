"""The shop's line for days that pass unplayed, as content (docs/decisions/days.md, "Every played day is worth playing"):
which authored fragments say what passed, keyed on the count of days and the calendar's event and feast ids, never on
text. Format, in `counter/days_passed.json` (an optional content kind; without it no line is said):

```
days_passed: {"counts": {case: line id, ...} (`COUNT_CASES`: how much time went by), "feasts": {case: line id, ...}
              (`FEAST_CASES`, for the feasts among them), "events": [event, ...], "rings": {case: line id, ...}
              (`RING_CASES`: once an ending is fixed, the rings that fell due on the days and hold), "and": str (what joins the last two
              fragments of a sentence), "then": str (what joins the others), "numbers": [str, ...] (the words for 1 to 19), "tens": [str, ...] (twenty to
              ninety), "hundred": str, "vignettes"?: [vignette, ...], "source"}
vignette:    {"day": game day, "line": line id} (said beside the feasts when that day is among the days passed)
event:       {"event": calendar event id, "met"?: villager id (said only once the player has met them),
              "alone"?: bool (always its own sentence; default false), "outranks"?: [event id, ...] (events left
              unsaid when this one is said), "long"?: [case, ...] (the cases still said
              over a pass longer than `LONG_PASS` days; default none), "lines": {case: line id, ...}, "source"}
```

The line is at most two sentences. When an event that stands `alone` is said, the count takes every other fragment but
those it `outranks`, and the event's sentence is the second; else the count, joined with one fragment when three are
said, then the other fragments, listed. A vignette is a fixed day's picture of the village (the winter after Martinmas,
docs/decisions/days.md, "Every played day is worth playing"); when one is said, the chalk's fragment is not.

The cases an event's `lines` must name follow from what the event is: the calendar water's `read_on` event the chalk
cases (`CHALK_CASES`), the Assessor's `visits_on` event his (`ASSESSOR_CASES`), any other the counted ones
(`COUNTED_CASES`). That check, and what the ids name, are across kinds (`content/days_passed/checks.py`)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ...fields import at, count, faults_as, flag, listed, mapping, obj, text, texts, unique
from ..error import ContentFormatError, source

LONG_PASS = 14
"""Days past which a pass is long: only the feasts and each event's `long` cases are said."""
MONTHS_PAST = 30
"""Days past which the count is in months."""
MONTH_DAYS = 30.4
"""Days in a month for that count: the months are rounded to the nearest whole (half up), "nearly" said when the days
fall short of the whole, and "over" when they run past it by `OVER_DAYS` or more."""
OVER_DAYS = 7
COUNT_CASES = ("day", "day_quiet", "days", "days_quiet", "month", "month_over", "months", "months_over", "nearly_months")
"""One day or several (`count`), each with a `_quiet` form for days that carry no calendar event; one month or over
one, several, over several or nearly several (`count`), past `MONTHS_PAST` days."""
COUNTED_CASES = ("one", "two", "many")
"""Once (`weekday`; a feast's `feast` too), twice (`first`, `last`: weekdays, or the two feasts' names), three times
or more (feasts: the first's and last's names as `first`, `last`)."""
FEAST_CASES = ("only", "only_quiet", *COUNTED_CASES)
"""The feasts among the days: `only` when the one day passed is a feast (`feast`), said in place of the count, and
`only_quiet` when that day carries no calendar event; else as counted."""
CHALK_CASES = ("moved", "moved_every", "named", "still", "still_every", "still_then_moved", "mixed")
"""One reading that moved or stood still (`weekday`), every reading so (`weekday`), every reading moved but one or more
only because a name was written that week (`named`, `weekday`), the first stuck and the rest moved, anything else."""
RING_CASES = ("one", "many")
"""Once an ending is fixed, one ring on the wall or more whose `due` falls on the days passed: they hold, since the
ending freezes the wall (docs/decisions/endings.md, "Once an ending is fixed, play is its own scenes"). Said in place
of the chalk's fragment."""
ASSESSOR_CASES = ("idle", "idle_every")
"""His visits that did nothing because the mark was moving: every one of two or more (`weekday`), else one
(`weekday`)."""


def cases_of(event: str, chalked_on: str | None, assessed_on: str | None) -> tuple[str, ...]:
    """The cases `event`'s fragments must name: the chalk's when the water is read on it, the Assessor's when he comes
    on it, else the counted ones."""
    if event == chalked_on:
        return CHALK_CASES
    return ASSESSOR_CASES if event == assessed_on else COUNTED_CASES


@dataclass(frozen=True)
class EventLines:
    event: str
    met: str | None
    """The villager the fragments name: they are said only once the player has met them."""
    lines: Mapping[str, str]
    source: str
    alone: bool = False
    long: tuple[str, ...] = ()
    outranks: tuple[str, ...] = ()


@dataclass(frozen=True)
class Vignette:
    day: int
    line: str


@dataclass(frozen=True)
class DaysPassed:
    counts: Mapping[str, str]
    feasts: Mapping[str, str]
    events: tuple[EventLines, ...]
    rings: Mapping[str, str]
    joiner: str
    then: str
    numbers: tuple[str, ...]
    tens: tuple[str, ...]
    hundred: str
    source: str
    vignettes: tuple[Vignette, ...] = ()

    @staticmethod
    def months(days: int) -> tuple[int, str]:
        """`days` as whole months, rounded half up at `MONTH_DAYS` a month, and `"nearly"` when that falls short,
        `"over"` when the days run `OVER_DAYS` or more past it, else `""`."""
        whole = int(days / MONTH_DAYS + 0.5)
        past = days - whole * MONTH_DAYS
        return whole, "nearly" if past < 0 else "over" if past >= OVER_DAYS else ""

    def listed(self, parts: list[str]) -> str:
        """`parts` joined as one sentence's run: `then` between each, `joiner` before the last."""
        return self.joiner.join([self.then.join(parts[:-1]), parts[-1]]) if len(parts) > 2 else self.joiner.join(parts)

    def number(self, n: int) -> str:
        """`n` (1 to 999) in words, "and" after the hundreds as the shop says it; the figures past that."""
        hundreds, rest = divmod(n, 100)
        if n < 1 or hundreds > len(self.numbers):
            return str(n)
        words = [f"{self.numbers[hundreds - 1]} {self.hundred}"] if hundreds else []
        return " and ".join([*words, *([self._below_hundred(rest)] if rest else [])])

    def _below_hundred(self, n: int) -> str:
        if n <= len(self.numbers):
            return self.numbers[n - 1]
        tens, ones = divmod(n, 10)
        word = self.tens[tens - 2]
        return word if ones == 0 else f"{word}-{self.numbers[ones - 1]}"


def _lines(data: Any, where: str) -> Mapping[str, str]:
    return {k: text(v, at(where, k)) for k, v in mapping(data, where).items()}


def _event(data: Any, where: str) -> EventLines:
    o = obj(data, where, ("event", "lines", "source"), ("met", "alone", "long", "outranks"))
    met = text(o["met"], at(where, "met")) if "met" in o else None
    alone = flag(o["alone"], at(where, "alone")) if "alone" in o else False
    long = texts(o["long"], at(where, "long"), 1) if "long" in o else ()
    outranks = texts(o["outranks"], at(where, "outranks"), 1) if "outranks" in o else ()
    return EventLines(text(o["event"], at(where, "event")), met, _lines(o["lines"], at(where, "lines")), source(o, where),
                      alone, long, outranks)


@faults_as(ContentFormatError)
def days_passed_from_data(data: Any, where: str = "") -> DaysPassed:
    o = obj(data, where, ("counts", "feasts", "events", "rings", "and", "then", "numbers", "tens", "hundred", "source"),
            ("vignettes",))
    ew = at(where, "events")
    events = tuple(_event(e, f"{ew}[{i}]") for i, e in enumerate(listed(o["events"], ew)))
    unique([e.event for e in events], ew)
    return DaysPassed(_lines(o["counts"], at(where, "counts")), _lines(o["feasts"], at(where, "feasts")), events,
                      _lines(o["rings"], at(where, "rings")),
                      text(o["and"], at(where, "and")), text(o["then"], at(where, "then")),
                      texts(o["numbers"], at(where, "numbers"), 19), texts(o["tens"], at(where, "tens"), 8),
                      text(o["hundred"], at(where, "hundred")), source(o, where), _vignettes(o.get("vignettes", []), at(where, "vignettes")))


def _vignettes(data: Any, where: str) -> tuple[Vignette, ...]:
    out: list[Vignette] = []
    for i, v in enumerate(listed(data, where)):
        w = f"{where}[{i}]"
        o = obj(v, w, ("day", "line"))
        out.append(Vignette(count(o["day"], at(w, "day")), text(o["line"], at(w, "line"))))
    return tuple(out)
