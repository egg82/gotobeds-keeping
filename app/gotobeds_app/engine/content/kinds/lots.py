"""The cart's lots, as content (docs/decisions/trade.md, "The cart's lots turn in a fixed order"): which of a calendar
event's sourcings are on offer each day the event comes, by a fixed rotation per season, never rolled. Format, in
`counter/lots.json` (an optional content kind; without it every sourcing of an event comes every day the event does):

```
lots: {"event": calendar event id, "name": str (who brings them, mid-sentence: "Josiah's cart"), "bought": line id (the
       shop's line for a lot bought: `pays` and `good` fill it), "unbought_some": line id (the End sheet's line for a held
       afternoon with a lot unbought: `good` fills it with every unbought lot's good, joined plainly), "needs": line id (a promise's note, when a cart lot brings what it lacks: `good` and `weekday`
       fill it), "missed": line id (a lapsing promise's note, naming the last cart that carried what it lacked: `good` and
       `weekday` fill it), "missed_into": line id (the same, when that cart's lot was bought and went into
       another promise's make: `good`, `due`, `who` and `remedy` fill it), "none_left": line id (a promise's note, in place of the cart's days, for an input no cart
       brings before it falls due: `good` fills it), "needs_today": line id (a promise's note, when the cart that brings what it lacks is today's:
       `good` and `slot` fill it), "last": line id (a second clause on it, when no other cart brings it before the promise falls due),
       "unbought_last": line id (the End sheet's line after "unbought_some", for a promise whose last cart in its window goes unbought: `good`,
       `who` and `remedy` fill it), "squeeze", "squeeze_many", "squeeze_others", "squeeze_others_many": line ids (a case's foot, when
       other open promises need an input too and fewer come than they all need: `who`, `good`, `count` and `due` fill
       them; one rival or more, one unit or more), "needed_too", "needed_too_two", "needed_too_others": line ids (what a wall
       note's line for that input ends with while the squeeze stands, for one other promise, two, or more: `who` fills
       them, `other` the second's name, `count` the number of the others after the first), "said": {payment id: str, ...} (each payment as `bought` says it),
       "seasons": {season id: [[sourcing id, ...], ...], ...}, "unheld"?: [sourcing id, ...] (what the cart brings on
       a day it comes that is marked `event_hold: false`, in place of the rotation, which does not count that day), "source"}
```

A season's list is its loads in order: the event's nth day of the year (counted from day 1) brings load n mod the list's
length, counted over the days the event comes that are not marked `event_hold: false`. What the ids name, and that every season has a list, is checked across kinds (`content/lots_checks.py`)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ...fields import at, faults_as, listed, mapping, obj, text, texts, unique
from ..error import ContentFormatError, source


@dataclass(frozen=True)
class Lots:
    event: str
    name: str
    bought: str
    unbought_some: str
    needs: str
    missed: str
    missed_into: str
    none_left: str
    squeeze: str
    squeeze_many: str
    squeeze_others: str
    squeeze_others_many: str
    needs_today: str
    last: str
    unbought_last: str
    needed_too: str
    needed_too_two: str
    needed_too_others: str
    said: Mapping[str, str]
    seasons: Mapping[str, tuple[tuple[str, ...], ...]]
    source: str
    unheld: tuple[str, ...] = ()


def _loads(data: Any, where: str) -> tuple[tuple[str, ...], ...]:
    loads = tuple(texts(v, f"{where}[{i}]", 1) for i, v in enumerate(listed(data, where, 1)))
    for i, load in enumerate(loads):
        unique(list(load), f"{where}[{i}]")
    return loads


@faults_as(ContentFormatError)
def lots_from_data(data: Any, where: str = "lots") -> Lots:
    o = obj(data, where, ("event", "name", "bought", "unbought_some", "needs", "missed", "missed_into", "none_left", "squeeze", "squeeze_many", "squeeze_others",
                                "squeeze_others_many", "needs_today", "last", "unbought_last", "needed_too", "needed_too_two",
                                "needed_too_others", "said", "seasons", "source"), ("unheld",))
    said = {k: text(v, at(at(where, "said"), k)) for k, v in mapping(o["said"], at(where, "said")).items()}
    sw = at(where, "seasons")
    seasons = {k: _loads(v, at(sw, k)) for k, v in mapping(o["seasons"], sw).items()}
    return Lots(text(o["event"], at(where, "event")), text(o["name"], at(where, "name")), text(o["bought"], at(where, "bought")),
                text(o["unbought_some"], at(where, "unbought_some")),
                text(o["needs"], at(where, "needs")), text(o["missed"], at(where, "missed")), text(o["missed_into"], at(where, "missed_into")),
                text(o["none_left"], at(where, "none_left")),
                text(o["squeeze"], at(where, "squeeze")), text(o["squeeze_many"], at(where, "squeeze_many")),
                text(o["squeeze_others"], at(where, "squeeze_others")), text(o["squeeze_others_many"], at(where, "squeeze_others_many")),
                text(o["needs_today"], at(where, "needs_today")), text(o["last"], at(where, "last")),
                text(o["unbought_last"], at(where, "unbought_last")),
                text(o["needed_too"], at(where, "needed_too")),
                text(o["needed_too_two"], at(where, "needed_too_two")), text(o["needed_too_others"], at(where, "needed_too_others")),
                said, seasons, source(o, where),
                 texts(o["unheld"], at(where, "unheld")) if "unheld" in o else ())
