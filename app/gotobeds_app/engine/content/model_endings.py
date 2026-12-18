"""The endings as content (docs/decisions/endings.md, "The patron who trusts you most picks the ending"; story bible,
Story tab, "Endings"). Which patron or pair has which ending is data; the rule that picks one is
`engine/endings/pick.py`. Format, in `story/endings.json` (an optional content kind; without it no ending is reached):

```
endings: {"day": int >= 1 (the day the ending is decided, and the first its scenes may be placed on),
          "endings": [ending, ...], "light_reach"?: int 0..100 or null (the percent of the simulator's seeded runs
          that should reach the light version of any ending), "coming"?: coming, "source"}
coming:  {"line": line id (the day label's line that sees the last day coming: the day before `day`, when the
          last patron's work can be done), "days": int >= 1 (how many days before that day it shows from)}
ending:  {"id", "kind": one of ENDING_KINDS, "patrons": [villager id, ...] (one for "patron", two for "mix", none for
          the rest), "finished"?: [patron, ...] (a mix only: whose ways must be finished for it to play),
          "unfinished"?: [patron, ...] (a mix only: whose ways must not be),
          "when"?: a `when` on beats only (a mix only: results that must stand so for it to play, such as Kit still
          kept for Boots that fit),
          "scenes"?: [scene id, ...] (the marsh only, and required there: what comes at the walk's dawn, in order),
          "card"?: scene id (an ending whose scenes are not written yet, and only one: the plain card its ending day
          shows instead; `engine/endings/after.py`, `has_scenes`),
          "fiction"?: [one of FICTIONS, ...] (what is true in the ending's world that more than one ending can share,
          for a `when` on `fiction`), "figures": [figure, ...] (required: who stands on the causeway in this ending's
          fiction once it is fixed; empty when Ebba stays where the gauge left her and no one else is out there),
          "fates": [fate, ...] (Everyone else is all right only, and required there: one per patron whose fate it
          needs met), "reach"?: int 0..100 or null (the percent of the simulator's seeded runs that should reach it, a tuning
          readout: `sim/story/reach.py`; null for no target), "exempt"?: true (nobody aims for it, it is the price of
          what the player did: the route floor owes it no second route and it carries no `reach`), "name"?: str,
          "closing"?: [scene id, ...] (its last image in each version), "end_card"?: [{"line": line id, "when"?: when},
          ...] (the first that holds; the last has no `when`), "source"}
close:   {"finale": [group, ...], "most": int 1..MOST_EPILOGUE, "pool": [group, ...]}, on `endings` as "close"?
group:   {"scenes": [scene id, ...] (at least 1; the first whose `when` holds plays), "skip"?: [ending id, ...],
          "kind": one of POOL_KINDS (a pool group only, and required there)}
fate:    {"patron": villager id, "not_by"?: [grimoire entry id, ...] (entries that write this patron's name on Ebba's
          list without meeting this fate; any other of their list entries written meets it, `endings/fixed.py`)}
figure:  {"who": one of FIGURES, "day": int >= 1 (the first day it stands there) or null (from the day the ending is
          fixed, for an ending that falls on no fixed day), "post": int >= 0 (the causeway post; 0 is the back step)
          or null (off the causeway: indoors, or gone from it)}
```

Ending ids are unique (`duplicate_id`); a kind with the wrong number of patrons is `bad_value` at `patrons`, and
`finished` or `unfinished` on a kind other than a mix, or naming someone not among its patrons, `bad_value` there;
`when` on a kind other than a mix, or with a condition not on a beat, `bad_value` at `when`;
`scenes` missing or empty on the marsh, or present on another kind, `bad_value` at `scenes`; `card` on the marsh,
`bad_value` at `card`; a `fiction` entry not in
FICTIONS, or listed twice, `bad_value` at `fiction`; `figures` absent, `missing_field`; a figure's `who` not in FIGURES, `bad_value` there, or
named twice, `bad_value` at `figures`. What the ids name, and that no patron, pair or kind is listed
twice, and that a figure's day falls on or after the ending day and within the window's posts, is checked across kinds (`content/endings/checks.py`)."""

from dataclasses import dataclass

from .model import News
from .model_when import When

ENDING_KINDS = ("patron", "mix", "shop", "spread_thin", "everyone_else", "marsh")
"""`"patron"`: the most trusted patron's own ending; `"mix"`: a pair's; `"shop"`: the back room never opened;
`"spread_thin"`: no way finished; `"everyone_else"`: every patron's fate met with remedies and releases alone;
`"marsh"`: the shopkeeper walked into the marsh, the years spent (`standing/costs.py`, `walk_day`)."""
PATRONS_OF_KIND = {"patron": 1, "mix": 2, "shop": 0, "spread_thin": 0, "everyone_else": 0, "marsh": 0}
FICTIONS = ("three_parishes", "ebba_home", "ebba_stranger", "ebba_away", "you_stayed")
FIGURES = ("ebba", "shopkeeper")
"""`"ebba"`: her figure, which the workings bring nearer until a figure of hers moves it; `"shopkeeper"`: the player's,
drawn in the window as the same still shape (docs/decisions/marsh.md, "Ebba comes up the causeway with the forbidden
work")."""
"""`"three_parishes"`: the back room serves three parishes, so the Assessor stops reading the door and comes to the back
door himself (story bible, Story tab, "The law"). Who is in the last scene: `"ebba_home"`, Ebba back and knowing you;
`"ebba_stranger"`, back and a stranger to you; `"ebba_away"`, not back; `"you_stayed"`, the shopkeeper still at the
counter, every ending but the marsh."""
MOST_EPILOGUE = 5
"""The most epilogue lines an ending's close may play (`Close.most` is held to it)."""


@dataclass(frozen=True)
class Stand:
    """Where a figure stands once the ending is fixed, from `day` on (docs/decisions/marsh.md, "Ebba comes up the
    causeway with the forbidden work")."""
    who: str
    day: int | None
    """The first day it stands there; None from the day the ending is fixed."""
    post: int | None
    """The causeway post it stands at from `day`; None when it is off the causeway."""


@dataclass(frozen=True)
class Coming:
    """The day label's line that sees the last day for work coming (`api/views/days/week.py`, `coming_line`)."""
    line: str
    days: int
    """How many days before the last day the line shows from."""


@dataclass(frozen=True)
class Fate:
    """A patron's fate in Everyone else is all right: met once any entry that writes their name on Ebba's list is written,
    apart from those in `not_by` (`endings/fixed.py`)."""
    patron: str
    not_by: tuple[str, ...] = ()
    """List entries about this patron that write the name for every other reader but do not meet this fate."""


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
    fiction: tuple[str, ...] = ()
    """What is true in the ending's world that a `when` on `fiction` keys on (`FICTIONS`)."""
    scenes: tuple[str, ...] = ()
    """The marsh's scenes, in the order they come at the walk's dawn; empty for every other kind."""
    figures: tuple[Stand, ...] = ()
    """Who stands on the causeway in this ending; Ebba stays where the gauge left her unless a figure of hers moves her."""
    card: str | None = None
    """The scene shown on the ending day while no scene of this ending is written, or None."""
    when: When | None = None
    """A mix's condition on beats' results, which must hold for it to play beside its ways; None for no condition."""
    reach: int | None = None
    """The percent of seeded runs that should reach it; None for no target."""
    fates: tuple[Fate, ...] = ()
    """Everyone else is all right's per-patron fates, each of which must be met; empty for every other kind."""
    exempt: bool = False
    """Nobody aims for it: the route floor owes it no second route, and it carries no `reach`."""
    name: str | None = None
    """What its end card calls it (display text)."""
    closing: tuple[str, ...] = ()
    """Its closing scenes, its last image in each version: the close comes before the first of them in its slot, and the
    end card after that slot (`engine/endings/close.py`)."""
    end_card: tuple[News, ...] = ()
    """The end card's line: the first candidate whose `when` holds, the last with none."""


POOL_KINDS = ("kept", "refused", "released", "fixed", "browband", "asked")
"""What a pool group tells, in the order the pool plays them (docs/decisions/endings.md, "The ending acknowledges what
the player did, then ends"): a person kept or called back, what was refused to someone's face, a release, a counter fix,
the browband, and last a group that only fills a slot the others leave spare (Josiah's ask)."""


@dataclass(frozen=True)
class CloseGroup:
    """Scenes of which the first whose `when` holds comes, and the rest do not."""
    scenes: tuple[str, ...]
    skip: tuple[str, ...] = ()
    """Endings it never plays in, since their own scenes already say it."""
    kind: str | None = None
    """A pool group's kind, one of `POOL_KINDS`; finale groups carry none."""


@dataclass(frozen=True)
class Close:
    """What every ending plays before its closing (docs/decisions/endings.md, "The ending acknowledges what the player
    did, then ends"): each finale group, then the first `most` pool groups, in data order, that play."""
    finale: tuple[CloseGroup, ...]
    most: int
    pool: tuple[CloseGroup, ...]


@dataclass(frozen=True)
class Endings:
    day: int
    endings: tuple[EndingType, ...]
    source: str
    light_reach: int | None = None
    """The percent of seeded runs that should reach the light version of any ending; None for no target."""
    close: Close | None = None
    """What every ending plays before its closing; None: nothing."""
    coming: Coming | None = None
    """The line that sees the last day for work coming; None: no line."""

    @property
    def last_day(self) -> int:
        """The last day any patron's work can be done: the day before the ending is decided."""
        return self.day - 1

    def of_kind(self, kind: str, patrons: frozenset[str] = frozenset()) -> EndingType | None:
        """The ending of `kind` for exactly `patrons`, or None."""
        return next((e for e in self.endings if e.kind == kind and frozenset(e.patrons) == patrons), None)
