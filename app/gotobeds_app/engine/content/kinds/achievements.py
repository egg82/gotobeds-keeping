"""The jars on the shelf, as content (docs/decisions/account.md, "Achievements belong to the account, not the save").
Format, in `account/achievements.json` (an optional content kind; without it the shelf is empty):

```
achievements: [achievement, ...]
achievement:  {"id", "title" (shown always, earned or not), "label" (Ebba's hand on the jar once earned),
               "earned_by": {EARNED_BY kind: str} (exactly one key), "spoiler"?: bool (default false: its title names
               something the player should meet before reading it, such as an ending; while not earned the jar shows
               no title, only dust), "source"}
```

`earned_by` is the condition, read by `standing/achievements.py` and never served to the page: `way` a patron whose
way's page is finished (its `finishes` piece written), `named` a patron whose name is on Ebba's list (`"any"`: anyone's),
`saltcote` `"changed"` (the count Cobb took is not what it has always been), `working` a kind of `State.workings` done
at least once, `met` a `Reply.meets` value some concluded visit's reply met, `ending` the id of the ending the save
reached (`State.ending`); an ending's jar is a spoiler. An id repeated is `duplicate_id` at the repeat's `id`; what each value names is
checked across kinds (`content/grimoire_checks.py`, `check_achievements`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import Fault, at, faults_as, flag, listed, mapping, obj, text, unique
from ..error import ContentFormatError, source

EARNED_BY = ("way", "named", "saltcote", "working", "met", "ending")


@dataclass(frozen=True)
class Achievement:
    id: str
    title: str
    label: str
    by: str
    """One of `EARNED_BY`."""
    of: str
    """What `by` names: a patron, a kind, or a value."""
    source: str
    spoiler: bool = False
    """While not earned, its title is not shown either."""


def _achievement(data: Any, where: str) -> Achievement:
    o = obj(data, where, ("id", "title", "label", "earned_by", "source"), ("spoiler",))
    bw = at(where, "earned_by")
    by = mapping(o["earned_by"], bw)
    if len(by) != 1:
        raise Fault(bw, "bad_value")
    kind, of = next(iter(by.items()))
    if kind not in EARNED_BY:
        raise Fault(at(bw, kind), "unknown_field")
    return Achievement(text(o["id"], at(where, "id")), text(o["title"], at(where, "title")),
                       text(o["label"], at(where, "label")), kind, text(of, at(bw, kind)), source(o, where),
                       flag(o["spoiler"], at(where, "spoiler")) if "spoiler" in o else False)


@faults_as(ContentFormatError)
def achievements_from_data(data: Any, where: str = "") -> tuple[Achievement, ...]:
    found = tuple(_achievement(a, f"{where}[{i}]") for i, a in enumerate(listed(data, where)))
    unique([a.id for a in found], where)
    return found
