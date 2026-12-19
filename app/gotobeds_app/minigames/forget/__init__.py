"""Forgetting, the working that removes someone from a person's mind (docs/systems/minigames.md, "Minigames"): fire spreading
through a bound bundle of herbs at the hearth, each herb one of the asker's memories. Light one herb, wet one so it
will not catch and cut one tie so fire cannot cross it; every herb that burns is forgotten. Pure: standard library
only, sharing the ring minigames' format checks (`..ring.fields`).

The contract, re-exported here; callers import from `gotobeds_app.minigames.forget`, never from its modules:

- `case_from_data(data) -> Case`: the case format (`parse.py`), with an optional guided First (`guide.py`);
  `CaseFormatError(where, reason)` on bad data.
- Stepping is plan, then commit. `start(case)` pencils nothing; `light`, `wet` and `cut` each return a new plan and
  are free; `reading(case, plan)` is the fire after them; `commit(case, plan)` lights it, returning an `Outcome`:
  `forgotten`, carrying the case's authored `outcome` id for its verdict and the herbs burnt, or `unforgotten`, which
  burns nothing so the player retries free. What it costs (a memory of the worker's per herb burnt) is the engine's
  (Costs). A refused step raises `Refused(reason)`.
- The guided First: `current_step(guide, plan)` and `allowed(guide, plan, act)`.
- `layout`: where each herb's card sits (`Herb.at`, `Case.height`) and the geometry that checks no thread runs through
  a card (`layout.blocked`, and `layout.crossings` over every width, which the content loader refuses a case on), at both widths the page is checked at (`layout.WIDTHS`).
- `plans(case)`, `winners(case)`, `fewest_memories(case)` and `check_case(case) -> Check` (`solver.py`): every
  authored case must pass `check_case`, which also plays its guide.
"""
from ..ring.fields import CaseFormatError
from . import layout
from .guide import allowed, check_guide, current_step
from .model import BURNABLE, KINDS, Case, Commit, Cut, Guide, Herb, Light, Piece, Plan, Step, Tie, Verdict, Wet
from .parse import case_from_data
from .rules import Outcome, Reading, Refused, Status, commit, cut, light, reading, start, unsourced, wet
from .solver import Check, check_case, fewest_memories, plans, walk, winners

__all__ = [
    "BURNABLE", "KINDS", "Case", "CaseFormatError", "Check", "Commit", "Cut", "Guide", "Herb", "Light", "Outcome",
    "Piece", "Plan", "Reading", "Refused", "Status", "Step", "Tie", "Verdict", "Wet", "allowed", "case_from_data",
    "check_case", "check_guide", "commit", "current_step", "cut", "fewest_memories", "layout", "light", "plans", "reading",
    "start", "unsourced", "walk", "wet", "winners",
]
