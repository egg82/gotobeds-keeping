"""The winter passages, as content (docs/decisions/days.md, "Every played day is worth playing"): for an ending whose
scenes jump past its day, the lines the shop says after the composed line for the days that pass, closing on the date its
herald named. Format, on `counter/days_passed.json` as "passages"?:

```
passage: {"ending": ending id, "herald": scene id (the ending's beat on the ending day that names the date),
          "day": game day (where the jump lands, the date the last line names), "feasts": [calendar feast id, ...] (the
          feasts the passage tells, left out of the composed line's feasts), "lines": [{"line": line id, "feast"?:
          calendar feast id (the feast this line tells)}, ...] (at least 1, one full sentence each, in play order),
          "source"}
```

A passage plays on the pass from the ending day once its ending is fixed (`api/views/days/passage.py`). What the ids
name, that every feast left out has a line telling it, and that every ending that jumps has one, are checked across kinds
(`content/days_passed/passage_checks.py`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import at, count, listed, obj, text, texts, unique
from ..error import source


@dataclass(frozen=True)
class PassageLine:
    line: str
    feast: str | None
    """The calendar feast this line tells; None for none."""


@dataclass(frozen=True)
class Passage:
    ending: str
    herald: str
    day: int
    feasts: tuple[str, ...]
    lines: tuple[PassageLine, ...]
    source: str


def _line(data: Any, where: str) -> PassageLine:
    o = obj(data, where, ("line",), ("feast",))
    return PassageLine(text(o["line"], at(where, "line")), text(o["feast"], at(where, "feast")) if "feast" in o else None)


def _passage(data: Any, where: str) -> Passage:
    o = obj(data, where, ("ending", "herald", "day", "feasts", "lines", "source"))
    lw = at(where, "lines")
    lines = tuple(_line(x, f"{lw}[{i}]") for i, x in enumerate(listed(o["lines"], lw, 1)))
    feasts = texts(o["feasts"], at(where, "feasts"))
    unique(list(feasts), at(where, "feasts"))
    return Passage(text(o["ending"], at(where, "ending")), text(o["herald"], at(where, "herald")),
                   count(o["day"], at(where, "day")), feasts, lines, source(o, where))


def passages_from_data(data: Any, where: str) -> tuple[Passage, ...]:
    passages = tuple(_passage(p, f"{where}[{i}]") for i, p in enumerate(listed(data, where)))
    unique([p.ending for p in passages], where)
    return passages
