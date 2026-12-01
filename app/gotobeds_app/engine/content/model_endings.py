"""The endings as content (docs/decisions.md, "The patron who trusts you most picks the ending"; story bible, Story tab,
"Endings"). Which patron or pair has which ending is data; the rule that picks one is `engine/endings/pick.py`. Format, in
`story/endings.json` (an optional content kind; without it no ending is reached):

```
endings: {"day": int >= 1 (the day the ending is decided, and the first its scenes may be placed on),
          "endings": [ending, ...], "source"}
ending:  {"id", "kind": one of ENDING_KINDS, "patrons": [villager id, ...] (one for "patron", two for "mix", none for
          the rest), "finished"?: [patron, ...] (a mix only: whose ways must be finished for it to play),
          "unfinished"?: [patron, ...] (a mix only: whose ways must not be),
          "scenes"?: [scene id, ...] (the marsh only, and required there: what comes at the walk's dawn, in order), "source"}
```

Ending ids are unique (`duplicate_id`); a kind with the wrong number of patrons is `bad_value` at `patrons`, and
`finished` or `unfinished` on a kind other than a mix, or naming someone not among its patrons, `bad_value` there;
`scenes` missing or empty on the marsh, or present on another kind, `bad_value` at `scenes`. What the ids name, and that no patron, pair or kind is listed twice, is checked across kinds (`content/endings/checks.py`)."""

from dataclasses import dataclass

ENDING_KINDS = ("patron", "mix", "shop", "spread_thin", "everyone_else", "marsh")
"""`"patron"`: the most trusted patron's own ending; `"mix"`: a pair's; `"shop"`: the back room never opened;
`"spread_thin"`: no way finished; `"everyone_else"`: every real problem fixed with remedies and releases alone;
`"marsh"`: the shopkeeper walked into the marsh, the years spent (`standing/costs.py`, `walk_day`)."""
PATRONS_OF_KIND = {"patron": 1, "mix": 2, "shop": 0, "spread_thin": 0, "everyone_else": 0, "marsh": 0}


@dataclass(frozen=True)
class EndingType:
    id: str
    kind: str
    patrons: tuple[str, ...]
    source: str
    finished: tuple[str, ...] = ()
    """A mix's patrons whose ways must be finished for it to play."""
    unfinished: tuple[str, ...] = ()
    """A mix's patrons whose ways must not be finished for it to play."""
    scenes: tuple[str, ...] = ()
    """The marsh's scenes, in the order they come at the walk's dawn; empty for every other kind."""


@dataclass(frozen=True)
class Endings:
    day: int
    endings: tuple[EndingType, ...]
    source: str

    def of_kind(self, kind: str, patrons: frozenset[str] = frozenset()) -> EndingType | None:
        """The ending of `kind` for exactly `patrons`, or None."""
        return next((e for e in self.endings if e.kind == kind and frozenset(e.patrons) == patrons), None)
