"""The ring minigames (docs/systems/minigames.md, "Minigames"): a keeping is a ring of charms on a cord, each acting on its
neighbours. This package holds ring threading, the keeping's working: fill the places so the ring holds its goal.
Pure: standard library only, nothing from the rest of the app. The reading in `rules.py` is the one unthreading
(a releasing) will share.

The contract, re-exported here; callers import from `gotobeds_app.minigames.ring`, never from its modules:

- `case_from_data(data) -> Case`: the case format (`parse.py`), with an optional guided First (`guide.py`);
  `CaseFormatError(where, reason)` on bad data.
- Stepping is plan, then commit. `start(case)` is an empty ring; `place` and `lift` each return a new plan and are
  free; `reading(case, plan)` is the live ring after any of them; `commit(case, plan)` ties it off, returning an
  `Outcome`: `held`, carrying the case's authored `outcome` id for the goal's verdict (the field a commission reads),
  with the side's `outcome` id when the ring holds the case's side subject too (`with_side`), or `slack`, which ties
  nothing so the player retries free. What a held ring costs is the engine's (Costs). Plans, cases and
  outcomes are immutable; a refused step raises `Refused(reason)` and changes nothing.
- The guided First: `current_step(guide, plan)` is the step a plan is on and `allowed(guide, plan, act)` whether an
  action is that step's one action.
- `rings(case)`, `winners(case)` and `check_case(case) -> Check` (`solver.py`): every authored case must pass
  `check_case`, which also plays its guide.
"""
from .fields import CaseFormatError
from .finished import finished
from .guide import allowed, check_guide, current_step
from .model import Case, Charm, Commit, Guide, Piece, Place, Plan, Side, Step, Subject
from .parse import case_from_data
from .rules import Act, Outcome, Reading, Refused, SubjectReading, commit, lift, place, reading, start, with_side
from .solver import MAX_WIN_SHARE, Check, Ring, canonical, check_case, rings, walk, winners

__all__ = [
    "MAX_WIN_SHARE", "Act", "Case", "CaseFormatError", "Charm", "Check", "Commit", "Guide", "Outcome", "Piece",
    "Place", "Plan", "Reading", "Refused", "Ring", "Side", "Step", "Subject", "SubjectReading", "allowed", "canonical",
    "case_from_data", "check_case", "check_guide", "commit", "current_step", "finished", "lift", "place", "reading", "rings",
    "start", "walk", "winners", "with_side",
]
