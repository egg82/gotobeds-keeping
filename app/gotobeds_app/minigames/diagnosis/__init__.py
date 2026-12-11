"""The diagnosis minigame (docs/systems/minigames.md, "Minigames"): a table of conditions by features, marks that rule
conditions out, a remedy per condition. Pure: standard library only, nothing from the rest of the app.

The contract, re-exported here; callers import from `gotobeds_app.minigames.diagnosis`, never from its modules:

- `case_from_data(data) -> Case`: the case format (`parse.py`); `CaseFormatError(where, reason)` on bad data.
- Stepping is plan, then commit. `Plan()` starts empty; `pencil`, `pick_condition` and `pick_remedy` each return a new
  plan and are free; `reading(case, plan)` is the live table after any of them; `commit(case, plan)` gives the
  remedy, returning an `Outcome` (`fizzled`: the grimoire does not list that remedy for that condition, so nothing is
  given and the player retries free; `cured` and `worsened` are judged by the truth). Nothing in diagnosis costs
  anything: back-room costs belong to the Costs system and the making minigames. Plans, cases and outcomes are
  immutable; a refused step raises `Refused(reason)` and changes nothing.
- Marks are the player's claim and are never checked against the truth; a condition that `reading` rules out may
  still be committed. `"either"` in a condition's `has` agrees with any mark and with the truth.
- `winners(case)` and `check_case(case) -> Verdict` (`solver.py`): every authored case must pass `check_case`.
- Each remedy carries an authored `outcome` id (the story consequence content keys on); diagnosis only compares them.
"""
from .model import Case, Condition, Feature, Plan, Remedy
from .parse import CaseFormatError, case_from_data
from .rules import Outcome, Reading, Refused, clashes, commit, pencil, pick_condition, pick_remedy, reading, survivors
from .solver import (
    MAX_BLIND_SHARE, MAX_WINNERS, MIN_READING_SHARE, Answer, Verdict, check_case, min_reading, winners,
)

__all__ = [
    "MAX_BLIND_SHARE", "MAX_WINNERS", "MIN_READING_SHARE", "Answer", "Case", "CaseFormatError", "Condition",
    "Feature", "Outcome", "Plan", "Reading", "Refused", "Remedy", "Verdict", "case_from_data", "check_case",
    "clashes", "commit", "min_reading", "pencil", "pick_condition", "pick_remedy", "reading", "survivors", "winners",
]
