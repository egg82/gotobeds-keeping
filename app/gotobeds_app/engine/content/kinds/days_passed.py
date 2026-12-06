"""The shop's line for days that pass unplayed, as content (docs/decisions/days.md, "Every played day is worth playing"):
which authored fragments say what passed, keyed on the count of days and the calendar's event and feast ids, never on
text. Format, in `counter/days_passed.json` (an optional content kind; without it no line is said):

```
days_passed: {"counts": {case: line id, ...} (`COUNT_CASES`: how much time went by), "feasts": {case: line id, ...}
              (`FEAST_CASES`, for the feasts among them), "events": [event, ...], "and": str (what joins two fragments
              into one sentence), "numbers": [str, ...] (the words for 1 to 19), "tens": [str, ...] (twenty to
              ninety), "hundred": str, "source"}
event:       {"event": calendar event id, "met"?: villager id (said only once the player has met them),
              "alone"?: bool (always its own sentence; default false), "long"?: [case, ...] (the cases still said
              over a pass longer than `LONG_PASS` days; default none), "lines": {case: line id, ...}, "source"}
```

The line is at most two sentences: the count, joined with one fragment when the rest would not fit, then the other
fragments, or the one event that stands `alone` when at most one other fragment is said (it is left out otherwise).

The cases an event's `lines` must name follow from what the event is: the calendar water's `read_on` event the chalk
cases (`CHALK_CASES`), the Assessor's `visits_on` event his (`ASSESSOR_CASES`), any other the counted ones
(`COUNTED_CASES`). That check, and what the ids name, are across kinds (`content/days_passed/checks.py`)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ...fields import at, faults_as, flag, listed, mapping, obj, text, texts, unique
from ..error import ContentFormatError, source

LONG_PASS = 14
"""Days past which a pass is long: only the feasts and each event's `long` cases are said."""
MONTHS_PAST = 30
"""Days past which the count is in months."""
MONTH_DAYS = 30.4
"""Days in a month for that count: the months are rounded to the nearest whole (half up), and "nearly" said when the
days fall short of the whole."""
COUNT_CASES = ("day", "day_quiet", "days", "days_quiet", "month", "months", "nearly_months")
"""One day or several (`count`), each with a `_quiet` form for days that carry no calendar event; one month, several,
or nearly several (`count`), past `MONTHS_PAST` days."""
COUNTED_CASES = ("one", "two", "many")
"""Once (`weekday`; a feast's `feast` too), twice (`first`, `last`: weekdays, or the two feasts' names), three times
or more (feasts: the first's and last's names as `first`, `last`)."""
FEAST_CASES = ("only", "only_quiet", *COUNTED_CASES)
"""The feasts among the days: `only` when the one day passed is a feast (`feast`), said in place of the count, and
`only_quiet` when that day carries no calendar event; else as counted."""
CHALK_CASES = ("moved", "moved_every", "still", "still_every", "still_then_moved", "mixed")
"""One reading that moved or stood still (`weekday`), every reading so (`weekday`), the first stuck and the rest moved,
anything else."""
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


@dataclass(frozen=True)
class DaysPassed:
    counts: Mapping[str, str]
    feasts: Mapping[str, str]
    events: tuple[EventLines, ...]
    joiner: str
    numbers: tuple[str, ...]
    tens: tuple[str, ...]
    hundred: str
    source: str

    @staticmethod
    def months(days: int) -> tuple[int, bool]:
        """`days` as whole months, rounded half up at `MONTH_DAYS` a month, and whether that falls short ("nearly")."""
        exact = days / MONTH_DAYS
        whole = int(exact + 0.5)
        return whole, exact < whole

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
    o = obj(data, where, ("event", "lines", "source"), ("met", "alone", "long"))
    met = text(o["met"], at(where, "met")) if "met" in o else None
    alone = flag(o["alone"], at(where, "alone")) if "alone" in o else False
    long = texts(o["long"], at(where, "long"), 1) if "long" in o else ()
    return EventLines(text(o["event"], at(where, "event")), met, _lines(o["lines"], at(where, "lines")), source(o, where),
                      alone, long)


@faults_as(ContentFormatError)
def days_passed_from_data(data: Any, where: str = "") -> DaysPassed:
    o = obj(data, where, ("counts", "feasts", "events", "and", "numbers", "tens", "hundred", "source"))
    ew = at(where, "events")
    events = tuple(_event(e, f"{ew}[{i}]") for i, e in enumerate(listed(o["events"], ew)))
    unique([e.event for e in events], ew)
    return DaysPassed(_lines(o["counts"], at(where, "counts")), _lines(o["feasts"], at(where, "feasts")), events, text(o["and"], at(where, "and")),
                      texts(o["numbers"], at(where, "numbers"), 19), texts(o["tens"], at(where, "tens"), 8),
                      text(o["hundred"], at(where, "hundred")), source(o, where))
