"""The shop's line for days that pass unplayed, as content (docs/decisions/days.md, "Every played day is worth playing"):
which authored fragments say what passed, keyed on the count of days and the calendar's event and feast ids, never on
text. Format, in `counter/days_passed.json` (an optional content kind; without it no line is said):

```
days_passed: {"counts": {case: line id, ...} (`COUNT_CASES`: how much time went by), "feasts": {case: line id, ...}
              (`COUNTED_CASES`, for the feasts among them), "events": [event, ...], "rings": {case: line id, ...}
              (`RING_CASES`: once an ending is fixed, the rings that fell due on the days and hold), "when": {case: line id, ...}
              (`WHEN_CASES`: the day a one-day chalk fragment is on), "and": str (what joins the last two
              fragments of a sentence), "then": str (what joins the others), "numbers": [str, ...] (the words for 1 to 19), "tens": [str, ...] (twenty to
              ninety), "hundred": str, "vignettes"?: [vignette, ...], "story_events"?: [story event, ...], "passages"?: [passage, ...] (`passages.py`), "winter"?: line id (the
              count in the composed line's place when a passage follows; needed with "passages"), "source"}
vignette:    {"day": game day, "line": line id} (said beside the feasts when that day is among the days passed)
story event: {"day": game day, "beat": visit or scene id, "name": str (the strip's name for it), "line": line id (the shop's
              line for the day passing, which fills the feast the day holds as `feast`)}: a feast day that is also a day in the story,
              named once the beat has been shown, since what it holds is public by then
event:       {"event": calendar event id, "met"?: villager id (said only once the player has met them),
              "alone"?: bool (always its own sentence, said in the calendar order of its first day; default false), "outranks"?: [event id, ...] (events left
              unsaid when this one is said), "long"?: [case, ...] (the cases still said
              over a pass longer than `LONG_PASS` days; default none), "lines": {case: [line id, ...]} (a bag of
              wordings of the one fact, at least 1, no id twice: the pass says the week's pick, `api/views/days/passed.py`),
              "source"}
```

The line opens with how many days have passed, as a sentence of its own. Then the fragments that are not `alone`, listed in one
sentence (less those an `alone` event said `outranks`), and each `alone` event said as a sentence of its own, ordered by
the day it first fell on. A vignette is a fixed day's picture of the village (the winter after Martinmas,
docs/decisions/days.md, "Every played day is worth playing"); when one is said, the chalk's fragment is not.

The cases an event's `lines` must name follow from what the event is: the calendar water's `read_on` event the chalk
cases (`CHALK_CASES`), the Assessor's `visits_on` event his (`ASSESSOR_CASES`), any other the counted ones
(`COUNTED_CASES`). That check, and what the ids name, are across kinds (`content/days_passed/checks.py`)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ...fields import at, count, faults_as, flag, listed, mapping, obj, text, texts, unique
from ..error import ContentFormatError, source
from .passages import Passage, passages_from_data

LONG_PASS = 14
"""Days later past which a pass is long: only the feasts and each event's `long` cases are said."""
MONTHS_PAST = 30
"""Days later past which the count is in months."""
MONTH_DAYS = 30.4
"""Days in a month for that count: the months are rounded to the nearest whole (half up), "nearly" said when the days
fall short of the whole, and "over" when they run past it by `OVER_DAYS` or more."""
OVER_DAYS = 7
COUNT_CASES = ("day", "day_quiet", "days", "days_quiet", "month", "month_over", "months", "months_over", "nearly_months")
"""How long ago the next played day is, as the line's own first sentence ("Five days have passed."): the next day or
several (`count`), the day and the several with a `_quiet` form for days that carry no calendar event, which counts the
days that went unplayed (the one's `weekday`, the several's `count`) and not the date difference; one month or over one, several, over
several or nearly several (`count`), past `MONTHS_PAST` days."""
COUNTED_CASES = ("one", "two", "many")
"""Once (`weekday`; a feast's `feast` too), twice (`first`, `last`: weekdays, or the two feasts' names), three times
or more (feasts: the first's and last's names as `first`, `last`)."""
CHALK_CASES = ("moved", "moved_every", "named", "still", "still_every", "still_then_moved", "mixed")
"""One reading that moved or stood still (`weekday`), every reading so (`weekday`), every reading moved but one or more
only because a name was written that week (`named`, `weekday`), the first stuck and the rest moved, anything else."""
RING_CASES = ("one", "many")
"""Once an ending is fixed, one ring on the wall or more whose `due` falls on the days passed: they hold, since the
ending freezes the wall (docs/decisions/endings.md, "Once an ending is fixed, play is its own scenes"). Said in place
of the chalk's fragment."""
WHEN_CASES = ("passed", "morning", "afternoon", "night")
"""The day a one-day chalk fragment (`moved`, `named`, `still`) says it is on, filled as its `when`: a day passed
(`weekday`), or the day play lands on, by the slot it lands in, so the Saturday being played is never told as "On
Saturday" (#977)."""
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
    lines: Mapping[str, tuple[str, ...]]
    source: str
    alone: bool = False
    long: tuple[str, ...] = ()
    outranks: tuple[str, ...] = ()


@dataclass(frozen=True)
class Vignette:
    day: int
    line: str


@dataclass(frozen=True)
class StoryEvent:
    day: int
    beat: str
    """The beat that makes the day public: the event is named only once it has been shown."""
    name: str
    line: str


@dataclass(frozen=True)
class DaysPassed:
    counts: Mapping[str, str]
    feasts: Mapping[str, str]
    events: tuple[EventLines, ...]
    rings: Mapping[str, str]
    when: Mapping[str, str]
    joiner: str
    then: str
    numbers: tuple[str, ...]
    tens: tuple[str, ...]
    hundred: str
    source: str
    vignettes: tuple[Vignette, ...] = ()
    story_events: tuple[StoryEvent, ...] = ()
    passages: tuple[Passage, ...] = ()
    winter: str | None = None
    """The line that opens the composed line, in place of the count, when a winter passage follows it."""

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


def _bags(data: Any, where: str) -> Mapping[str, tuple[str, ...]]:
    bags = {k: texts(v, at(where, k), 1) for k, v in mapping(data, where).items()}
    for k, bag in bags.items():
        unique(list(bag), at(where, k))
    return bags


def _event(data: Any, where: str) -> EventLines:
    o = obj(data, where, ("event", "lines", "source"), ("met", "alone", "long", "outranks"))
    met = text(o["met"], at(where, "met")) if "met" in o else None
    alone = flag(o["alone"], at(where, "alone")) if "alone" in o else False
    long = texts(o["long"], at(where, "long"), 1) if "long" in o else ()
    outranks = texts(o["outranks"], at(where, "outranks"), 1) if "outranks" in o else ()
    return EventLines(text(o["event"], at(where, "event")), met, _bags(o["lines"], at(where, "lines")), source(o, where),
                      alone, long, outranks)


@faults_as(ContentFormatError)
def days_passed_from_data(data: Any, where: str = "") -> DaysPassed:
    o = obj(data, where, ("counts", "feasts", "events", "rings", "when", "and", "then", "numbers", "tens", "hundred", "source"),
            ("vignettes", "story_events", "passages", "winter"))
    ew = at(where, "events")
    events = tuple(_event(e, f"{ew}[{i}]") for i, e in enumerate(listed(o["events"], ew)))
    unique([e.event for e in events], ew)
    return DaysPassed(_lines(o["counts"], at(where, "counts")), _lines(o["feasts"], at(where, "feasts")), events,
                      _lines(o["rings"], at(where, "rings")), _lines(o["when"], at(where, "when")),
                      text(o["and"], at(where, "and")), text(o["then"], at(where, "then")),
                      texts(o["numbers"], at(where, "numbers"), 19), texts(o["tens"], at(where, "tens"), 8),
                      text(o["hundred"], at(where, "hundred")), source(o, where), _vignettes(o.get("vignettes", []), at(where, "vignettes")),
                      _story_events(o.get("story_events", []), at(where, "story_events")),
                      passages_from_data(o.get("passages", []), at(where, "passages")),
                      text(o["winter"], at(where, "winter")) if "winter" in o else None)


def _vignettes(data: Any, where: str) -> tuple[Vignette, ...]:
    out: list[Vignette] = []
    for i, v in enumerate(listed(data, where)):
        w = f"{where}[{i}]"
        o = obj(v, w, ("day", "line"))
        out.append(Vignette(count(o["day"], at(w, "day")), text(o["line"], at(w, "line"))))
    return tuple(out)


def _story_events(data: Any, where: str) -> tuple[StoryEvent, ...]:
    out: list[StoryEvent] = []
    for i, v in enumerate(listed(data, where)):
        w = f"{where}[{i}]"
        o = obj(v, w, ("day", "beat", "name", "line"))
        out.append(StoryEvent(count(o["day"], at(w, "day")), text(o["beat"], at(w, "beat")), text(o["name"], at(w, "name")),
                              text(o["line"], at(w, "line"))))
    unique([str(e.day) for e in out], where)
    return tuple(out)
