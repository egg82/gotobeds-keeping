"""The content's calling cases (`callings.json`), and each one as the engine's `Calling`: the only place the witch bottle
and the engine meet.

```
[{"ring": ring id, "everyday": true, "repeats": case id, "source": source, ...the witch bottle case format (`minigames.bottle.case_from_data`)}, ...]
```

`ring` is the `calling_back` content ring a calling back hangs on the wall (design ruling on #99: what is called back is
still kept, so it is a ring, held by the water, with no due date). `everyday` (optional, default false) marks an
everyday bottle, made up at the counter for a customer and hanging nothing (docs/decisions/workings.md, "Every working
has an everyday form at the counter"): it has no `ring`, and every other case must have one. `repeats` (optional) names an
earlier case this one deliberately gives the same answer as, which exempts that one pair from the `same_answer` check
(`checks.py`). `source` is every content
entry's (`"draft"` for lines still to review). `ContentFormatError` at `callings`, or at `callings[i]` plus the case
format's own path: `missing_field` or `bad_type` at `.ring` (`unknown_field` there beside `everyday`), `bad_type` at
`.everyday` or `.repeats`, `missing_field` or `bad_value` at `.source`, `bad_value` at `.side` for a calling back with a side
(only an everyday bottle may be sealed with one: a calling back is paid in years, and no side price is built), `duplicate_id` at `callings[i].id`. The checks across kinds
are `checks.py`."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, TypeGuard

from ...engine import MISS, SOURCES, Called, ContentFormatError, Refused
from ...minigames import bottle


@dataclass(frozen=True)
class BottleCalling:
    """Calling case `case`, hanging content ring `ring` when it calls; an `everyday` bottle hangs none (`ring` None)."""
    ring: str | None
    case: bottle.Case
    source: str = "draft"
    everyday: bool = False
    repeats: str | None = None
    """The id of the case whose answer this one deliberately shares."""

    @property
    def guided(self) -> bool:
        return self.case.guide is not None

    @property
    def binds(self) -> tuple[str, ...]:
        return ()

    @property
    def reaches(self) -> tuple[str, ...]:
        """The kind of each subject the case's goal comes to."""
        return tuple(self.case.subject(s).kind for s in self.case.goal.comes)

    def seal(self, layers: tuple[str, ...]) -> Called:
        """The bottle of `layers`, bottom first (the case's laid layers first), sealed: its `outcome` id and the stock ingredients it uses up. The
        minigame's refusal codes pass through as the engine's; a bottle that calls the wrong thing is refused
        `uncalled`, so it costs nothing."""
        try:
            result = bottle.seal(self.case, bottle.Plan(layers))
        except bottle.Refused as refused:
            raise Refused(refused.reason) from None
        if result.outcome is None:
            raise Refused(MISS)
        return Called(result.outcome, result.uses)


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


def _calling(entry: Any, w: str) -> BottleCalling:
    if not _is_map(entry):
        raise ContentFormatError(w, "bad_type")
    everyday = entry.get("everyday", False)
    if not isinstance(everyday, bool):
        raise ContentFormatError(f"{w}.everyday", "bad_type")
    repeats = entry.get("repeats")
    if repeats is not None and not isinstance(repeats, str):
        raise ContentFormatError(f"{w}.repeats", "bad_type")
    ring = entry.get("ring")
    if everyday and "ring" in entry:
        raise ContentFormatError(f"{w}.ring", "unknown_field")
    if not everyday and (not isinstance(ring, str) or not ring):
        raise ContentFormatError(f"{w}.ring", "missing_field" if ring is None else "bad_type")
    origin = entry.get("source")
    if origin not in SOURCES:
        raise ContentFormatError(f"{w}.source", "missing_field" if origin is None else "bad_value")
    try:
        case = bottle.case_from_data({k: v for k, v in entry.items() if k not in ("ring", "everyday", "repeats", "source")})
    except bottle.CaseFormatError as e:
        raise ContentFormatError(f"{w}.{e.where}" if e.where else w, e.reason) from None
    if not everyday and case.side is not None:
        raise ContentFormatError(f"{w}.side", "bad_value")
    return BottleCalling(ring if isinstance(ring, str) else None, case, origin, everyday, repeats)


def callings_from_data(data: Any) -> dict[str, BottleCalling]:
    """Each calling case in the list `data` by case id, or `ContentFormatError` (module docstring)."""
    if not _is_list(data):
        raise ContentFormatError("callings", "bad_type")
    out: dict[str, BottleCalling] = {}
    for i, entry in enumerate(data):
        c = _calling(entry, f"callings[{i}]")
        if c.case.id in out:
            raise ContentFormatError(f"callings[{i}].id", "duplicate_id")
        out[c.case.id] = c
    return out
