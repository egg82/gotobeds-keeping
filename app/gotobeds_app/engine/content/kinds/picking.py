"""Bryony's picking (docs/decisions/trade.md, "Bryony walks the route you pick"): the calendar event whose sourcings are
Ebba's routes, when the walks stop for good, and what the shop says. Format, in `counter/picking.json` (an optional content
kind; without it an event's sourcings come every day it holds):

```
picking: {"event": calendar event id (its sourcings are the routes), "closed": when (the walks stop while it holds: the
          walker has asked for a keeping), "wary": when (the walker leaves the basket on the step and takes the route from a
          slip), "prompt": line id, "prompt_wary": line id (what the counter's slip says while a route can be picked),
          "walked": line id, "walked_wary": line id (the shop's line for a route picked), "source"}
```

Which routes come on a day is each route's own `windows` (`supply/comes.py`, `brings_on`); what the ids name is checked
across kinds (`content/source_checks.py`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import at, faults_as, obj, text
from ..error import ContentFormatError, source
from ..model_when import When
from .when_data import when_from_data


@dataclass(frozen=True)
class Picking:
    event: str
    closed: When
    wary: When
    prompt: str
    prompt_wary: str
    walked: str
    walked_wary: str
    source: str


@faults_as(ContentFormatError)
def picking_from_data(data: Any, where: str = "picking") -> Picking:
    o = obj(data, where, ("event", "closed", "wary", "prompt", "prompt_wary", "walked", "walked_wary", "source"))
    line = {k: text(o[k], at(where, k)) for k in ("prompt", "prompt_wary", "walked", "walked_wary")}
    return Picking(event=text(o["event"], at(where, "event")), closed=when_from_data(o["closed"], at(where, "closed")),
                   wary=when_from_data(o["wary"], at(where, "wary")), source=source(o, where), **line)
