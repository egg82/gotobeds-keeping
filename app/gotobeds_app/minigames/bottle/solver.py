"""The witch bottle solver, and the check every authored case runs through in CI (`check_case`).

A *bottle* is one stack of distinct items, bottom first, as tall as the case's `layers`. A bottle *wins* when sealing it
calls (the reading is answered). A shorter stack never wins once the case passes, since `layers` is the fewest a
calling needs.

`check_case` returns every failure, in this order, each against a named constant (tuning numbers, set here and nowhere
else). The reason is docs/decisions/teaching.md, "Minigames teach by trying, not by text": a case is a puzzle that
reading the bottle solves and stacking blindly does not, and a wasted layer shows.

1. Solvable: at least one bottle wins. Failure: `no_winner`.
2. No shortcut: the winning share of bottles is at most `MAX_WIN_SHARE` (the ring threading's). Failure:
   `shortcut_guess`.
3. No layer to spare: `layers` is the fewest any winning stack uses, so a wasted layer leaves the bottle short.
   Failure: `layers_to_spare`.
4. A guided First or teach, when the case has one, is sound (`guide.check_guide`; its failure code follows), and a
   teach's layers are the start of some winning bottle, so the step it guides never leads away from an answer.
   Failure: `teach_off_path`.
"""
from dataclasses import dataclass, replace
from itertools import permutations

from ..ring.solver import MAX_WIN_SHARE
from .guide import check_guide, is_teach
from .model import Add, Case, Plan
from .rules import reading

NO_WINNER = "no_winner"
SHORTCUT_GUESS = "shortcut_guess"
LAYERS_TO_SPARE = "layers_to_spare"
TEACH_OFF_PATH = "teach_off_path"


@dataclass(frozen=True)
class Check:
    """What `check_case` measured. `bottles` is every bottle, item ids bottom first; `winners` those that call;
    `win_share` winners over bottles. `failures` holds the codes above, in that order; empty means the case passes."""
    bottles: tuple[tuple[str, ...], ...]
    winners: tuple[tuple[str, ...], ...]
    win_share: float
    failures: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.failures


def _stacks(case: Case, height: int) -> tuple[tuple[str, ...], ...]:
    return tuple(permutations([i.id for i in case.items], height))


def _wins(case: Case, stack: tuple[str, ...]) -> bool:
    return reading(case, Plan(stack)).status == "answered"


def bottles(case: Case) -> tuple[tuple[str, ...], ...]:
    """Every bottle of `case`, in the order the case lists its items."""
    return _stacks(case, case.layers)


def winners(case: Case) -> tuple[tuple[str, ...], ...]:
    """The bottles of `case` that call."""
    return tuple(b for b in bottles(case) if _wins(case, b))


def fewest_layers(case: Case) -> int | None:
    """The fewest layers any stack that calls uses, at any height; None when none calls."""
    unbounded = replace(case, layers=len(case.items))
    return next((h for h in range(1, len(case.items) + 1) if any(_wins(unbounded, s) for s in _stacks(case, h))), None)


def check_case(case: Case) -> Check:
    """Run the checks (module docstring) on `case`."""
    every = bottles(case)
    won = tuple(b for b in every if _wins(case, b))
    share = len(won) / len(every)
    fewest = fewest_layers(case)
    failures = tuple(code for code, bad in (
        (NO_WINNER, not won),
        (SHORTCUT_GUESS, share > MAX_WIN_SHARE),
        (LAYERS_TO_SPARE, fewest is not None and case.layers > fewest),
    ) if bad)
    guided = check_guide(case, case.guide) if case.guide is not None else ()
    if not guided and case.guide is not None and is_teach(case.guide):
        taught = tuple(s.act.item for s in case.guide.steps if isinstance(s.act, Add))
        guided = () if any(w[:len(taught)] == taught for w in won) else (TEACH_OFF_PATH,)
    return Check(every, won, share, failures + guided)
