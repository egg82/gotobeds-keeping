"""The releasing case format: a JSON-shaped dict in, a `Case` out. Unknown and missing fields are refused at every
level; charms and subjects are written as the ring threading's (`..parse`).

```
{"id": str,
 "charms":   [charm, ...],                          # round the cord in order, clockwise from the top: 2 to MAX_PLACES
 "subjects": [{"id": str, "name": str}, ...],
 "frees":    [subject id, ...],                     # at least one, each once
 "hours":    int,                                   # 1 to the number of charms
 "outcome":  str,
 "guide":    {...}}                                 # optional: the guided First (`guide.py`)
```
"""
from typing import Any

from ..fields import CaseFormatError, count, obj, rows, text, unique
from ..parse import charm_from, subjects_from
from .guide import guide_from_data
from .model import Case

# Higher than the threading's: a releasing's solver grows with its hours, a threading's with every order of its places.
# The cord art is cut for every count up to it (tools/assets/specs/rings.py).
MAX_PLACES = 9
TOP = ("id", "charms", "subjects", "frees", "hours", "outcome")


def case_from_data(data: Any) -> Case:
    """The `Case` that `data` describes, or `CaseFormatError`."""
    top = obj(data, "", TOP, ("guide",))
    subjects = subjects_from(top["subjects"])
    sids = [s.id for s in subjects]
    given = rows(top["charms"], "charms")
    if len(given) < 2:
        raise CaseFormatError("charms", "too_few")
    if len(given) > MAX_PLACES:
        raise CaseFormatError("charms", "too_many")
    charms = tuple(charm_from(row, f"charms[{i}]", sids) for i, row in enumerate(given))
    unique([c.id for c in charms], "charms")
    frees = tuple(text(f, f"frees[{i}]") for i, f in enumerate(rows(top["frees"], "frees")))
    if not frees:
        raise CaseFormatError("frees", "too_few")
    for i, f in enumerate(frees):
        if f not in sids:
            raise CaseFormatError(f"frees[{i}]", "unknown_id")
    unique(list(frees), "frees")
    hours = count(top["hours"], "hours", 1, len(charms))
    guide = guide_from_data(top["guide"], [c.id for c in charms], sids) if "guide" in top else None
    return Case(text(top["id"], "id"), charms, subjects, frees, hours, text(top["outcome"], "outcome"), guide)
