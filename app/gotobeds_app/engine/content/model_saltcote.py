"""The Saltcote count as content (docs/decisions/marsh.md, "Cobb counts the Saltcote children"): the children kept in
the Saltcote shallows, which Cobb counts on one of his visit days. Format, in `saltcote.json` (an optional content kind;
without it nobody counts):

```
saltcote: {"day": int >= 1 (the day he counts; one of the Assessor's visit days), "base": int >= 0 (children who
           stand whatever the save does), "always": int >= 1 (what the count has always read, so a change shows),
           "children": [child, ...], "source"}
child:    {"id", "stands": a `when` (the child stands in the shallows only while it holds), "home"?: scene id (the
           scene that shows the child walking home: it comes exactly when the child no longer stands), "source"}
```

Child ids are unique (`duplicate_id`). What the ids and the `when` name is checked across kinds (`content/checks.py`,
`content/when_checks.py`)."""

from dataclasses import dataclass

from .model_when import When


@dataclass(frozen=True)
class Child:
    id: str
    """What the endings read: whether this child still stands."""
    stands: When
    source: str
    home: str | None = None


@dataclass(frozen=True)
class Saltcote:
    day: int
    base: int
    always: int
    children: tuple[Child, ...]
    source: str
