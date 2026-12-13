"""The witch bottle, the calling-back working (docs/systems/minigames.md, "Minigames"): layers in a sealed bottle, each acting on
the layer beneath it, with the bottle's reading live after every layer. It shares the ring minigames' case-format
checks, refusal and win-share limit (`gotobeds_app.minigames.ring`). Pure: standard library only.

The contract, re-exported here; callers import from `gotobeds_app.minigames.bottle`, never from its modules:

- `case_from_data(data) -> Case`: the case format (`parse.py`), with an optional guided First (`guide.py`);
  `CaseFormatError(where, reason)` on bad data.
- Stepping is plan, then commit. `start(case)` is an empty bottle; `add` and `take_out` each return a new plan and are
  free; `reading(case, plan)` is what each layer calls and who comes; `seal(case, plan)` seals it, returning an
  `Outcome`: `called`, carrying the case's authored `outcome` id and the stock ingredients its layers use, or
  `uncalled`, which does nothing so the player retries free. What a calling back costs is the engine's (Costs). A
  refused step raises `Refused(reason)`.
- `Case.laid`: item ids already in the bottle when it opens, bottom first. `start` begins with them, `take_out` refuses
  them (`laid_layer`), and `added(case, plan)` is the layers on top, which a guide's steps are for.
- The guided First: `current_step(guide, plan)` and `allowed(guide, plan, act)`.
- `Case.side`: a worse bottle the case accepts, catching the goal and one more subject, sealed with the side's outcome
  (`with_side`); `side_winners(case)` lists them.
- `bottles(case)`, `winners(case)`, `fewest_layers(case)` and `check_case(case) -> Check` (`solver.py`): every authored
  case must pass `check_case`, which also plays its guide.
"""
from ..ring.fields import CaseFormatError
from ..ring.rules import Refused
from .guide import added, allowed, check_guide, current_step
from .model import Add, Case, Goal, Guide, Item, Piece, Plan, Seal, Side, Step, Subject
from .parse import case_from_data
from .rules import Call, Outcome, Reading, Status, add, reading, seal, start, take_out, with_side
from .solver import Check, bottles, check_case, fewest_layers, side_winners, walk, winners

__all__ = [
    "Add", "added", "Call", "Case", "CaseFormatError", "Check", "Goal", "Guide", "Item", "Outcome", "Piece", "Plan", "Reading",
    "Refused", "Seal", "Side", "Status", "Step", "Subject", "add", "allowed", "bottles", "case_from_data", "check_case",
    "check_guide", "current_step", "fewest_layers", "reading", "seal", "side_winners", "start", "take_out", "walk", "winners",
    "with_side",
]
