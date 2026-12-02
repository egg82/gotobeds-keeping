"""The releasing case format: a JSON-shaped dict in, a `Case` out. Unknown and missing fields are refused at every
level; charms and subjects are written as the ring threading's (`..parse`).

```
{"id": str,
 "charms":   [charm, ...],                          # round the cord in order, clockwise from the top: 2 to MAX_PLACES;
                                                    # each may carry "of": subject id, the visit it belongs to
 "subjects": [{"id": str, "name": str}, ...],
 "frees":    [subject id, ...],                     # at least one, each once
 "settled":  [subject id, ...],                     # optional: of `frees`, each once, not all of them
 "hours":    int,                                   # 1 to the number of charms
 "outcome":  str,
 "guide":    {...}}                                 # optional: the guided First (`guide.py`)
```
`settled` subjects were freed by an earlier releasing on the same keeping: `settled_not_freed` for one not in `frees`,
`nothing_to_free` when every one of `frees` is settled. A charm with `of` is in play only in a releasing whose `frees`
holds that subject, and goes with it once it is settled; one without belongs to the whole ring.
"""
from typing import Any

from ..fields import CaseFormatError, count, mapping, obj, rows, text, unique
from ..parse import charm_from, subjects_from
from .guide import guide_from_data
from .model import Case

# Higher than the threading's: a releasing's solver grows with its hours, a threading's with every order of its places.
# The cord art is cut for every count up to it (tools/assets/specs/rings.py).
MAX_PLACES = 10
TOP = ("id", "charms", "subjects", "frees", "hours", "outcome")


def case_from_data(data: Any) -> Case:
    """The `Case` that `data` describes, or `CaseFormatError`."""
    top = obj(data, "", TOP, ("guide", "settled"))
    subjects = subjects_from(top["subjects"])
    sids = [s.id for s in subjects]
    given = rows(top["charms"], "charms")
    if len(given) < 2:
        raise CaseFormatError("charms", "too_few")
    if len(given) > MAX_PLACES:
        raise CaseFormatError("charms", "too_many")
    split = [_split_of(row, f"charms[{i}]", sids) for i, row in enumerate(given)]
    charms = tuple(charm_from(row, f"charms[{i}]", sids) for i, (row, _) in enumerate(split))
    unique([c.id for c in charms], "charms")
    of = tuple((c.id, subject) for c, (_, subject) in zip(charms, split) if subject is not None)
    frees = tuple(text(f, f"frees[{i}]") for i, f in enumerate(rows(top["frees"], "frees")))
    if not frees:
        raise CaseFormatError("frees", "too_few")
    for i, f in enumerate(frees):
        if f not in sids:
            raise CaseFormatError(f"frees[{i}]", "unknown_id")
    unique(list(frees), "frees")
    settled = _settled(top.get("settled", []), frees)
    hours = count(top["hours"], "hours", 1, len(charms))
    guide = guide_from_data(top["guide"], [c.id for c in charms], sids) if "guide" in top else None
    return Case(text(top["id"], "id"), charms, subjects, frees, hours, text(top["outcome"], "outcome"), guide, settled, of)


def _split_of(row: Any, w: str, subjects: list[str]) -> tuple[Any, str | None]:
    """The charm row without its `of`, and the subject `of` names (None when absent)."""
    r = mapping(row, w)
    if "of" not in r:
        return r, None
    subject = text(r["of"], w + ".of")
    if subject not in subjects:
        raise CaseFormatError(w + ".of", "unknown_id")
    return {k: v for k, v in r.items() if k != "of"}, subject


def _settled(data: Any, frees: tuple[str, ...]) -> tuple[str, ...]:
    settled = tuple(text(s, f"settled[{i}]") for i, s in enumerate(rows(data, "settled")))
    for i, s in enumerate(settled):
        if s not in frees:
            raise CaseFormatError(f"settled[{i}]", "settled_not_freed")
    unique(list(settled), "settled")
    if set(frees) <= set(settled):
        raise CaseFormatError("settled", "nothing_to_free")
    return settled
