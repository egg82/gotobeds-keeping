"""Unthreading, the releasing working (docs/systems/minigames.md, "Minigames"): a cascade of removals from a keeping's ring. Take
charms off one at a time and the cord closes up behind each, so neighbours change and what was held can be freed. It
reads the ring the way threading does (`gotobeds_app.minigames.ring`), sharing its charms and reading. Pure: standard
library only.

The contract, re-exported here; callers import from `gotobeds_app.minigames.ring.unthread`, never from its modules:

- `case_from_data(data) -> Case`: the case format (`parse.py`), with an optional guided First (`guide.py`);
  `CaseFormatError(where, reason)` on bad data.
- Stepping is plan, then commit. `start(case)` is the keeping as it hangs; `take` and `undo` each return a new plan
  and are free; `reading(case, plan)` is the cord after them, with each subject's settled fate and the releasing's
  status; `commit(case, plan)` unthreads it, returning an `Outcome`: `released`, carrying the case's authored
  `outcome` id and `partial` (the keeping still holds someone), or `unreleased`, which does nothing so the player
  retries free. What a releasing costs is the engine's (Costs). A refused step raises `Refused(reason)`.
- The guided First: `current_step(guide, plan)` and `allowed(guide, plan, act)`.
- `plans(case)`, `winners(case)`, `fewest_hours(case)` and `check_case(case) -> Check` (`solver.py`): every authored
  case must pass `check_case`, which also plays its guide. `one_tap(case)`: the plan a releasing with one winning charm
  set and no guided First plays in one tap, else None.
"""
from ..fields import CaseFormatError
from ..model import Charm, Commit, Piece, Subject
from ..rules import Act, Refused, SubjectReading
from .guide import allowed, check_guide, current_step
from .model import Case, Guide, Plan, Step, Take
from .parse import case_from_data
from .rules import Fate, Outcome, Reading, Status, commit, reading, start, take, undo
from .solver import Check, check_case, fewest_hours, one_tap, plans, walk, winners

__all__ = [
    "Act", "Case", "CaseFormatError", "Charm", "Check", "Commit", "Fate", "Guide", "Outcome", "Piece", "Plan", "Reading",
    "Refused", "Status", "Step", "Subject", "SubjectReading", "Take", "allowed", "case_from_data", "check_case",
    "check_guide", "commit", "current_step", "fewest_hours", "one_tap", "plans", "reading", "start", "take", "undo", "walk", "winners",
]
