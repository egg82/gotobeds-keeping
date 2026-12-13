"""The witch bottle solver, and the check every authored case runs through in CI (`check_case`).

A *bottle* is one stack of distinct items, bottom first, as tall as the case's `layers`, beginning with the case's `laid`
layers (so a winner includes them). `fewest_layers` and the "no layer to spare" check count the layers added on top. A bottle *wins* when sealing it
calls (the reading is answered). A shorter stack never wins once the case passes, since `layers` is the fewest a
calling needs. A *side winner* is a stack of any height up to the case's `layers` that seals with the case's `side`
(`rules.with_side`); it is never a winner, so only the clean winners count for the share, the layers and the answer.

`check_case` returns every failure, in this order, each against a named constant (tuning numbers, set here and nowhere
else). The reason is docs/decisions/teaching.md, "Minigames teach by trying, not by text": a case is a puzzle that
reading the bottle solves and stacking blindly does not, and a wasted layer shows.

1. Solvable: at least one bottle wins. Failure: `no_winner`.
2. No shortcut: the winning share of bottles is at most `MAX_WIN_SHARE` (the ring threading's). Failure:
   `shortcut_guess`.
3. No layer to spare: `layers` is the fewest any winning stack uses, so a wasted layer leaves the bottle short.
   Failure: `layers_to_spare`.
4. A side can happen: a case naming a `side` has a side winner. Failure: `unreachable_side`.
5. A guided First, when the case has one, is sound (`guide.check_guide`; its failure code follows).
"""
from dataclasses import dataclass
from itertools import permutations

from ..ring.solver import MAX_WIN_SHARE
from .guide import check_guide
from ..walk import DONE, LAST_WHY, PUT_IN, SEAL
from .finished import finished
from .model import Add, Case, Guide, Piece, Plan, Seal, Step
from .rules import reading, with_side

NO_WINNER = "no_winner"
SHORTCUT_GUESS = "shortcut_guess"
LAYERS_TO_SPARE = "layers_to_spare"
UNREACHABLE_SIDE = "unreachable_side"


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


def _stacks(case: Case, added: int) -> tuple[tuple[str, ...], ...]:
    """Every stack of `added` more layers on the laid ones."""
    rest = [i.id for i in case.items if i.id not in case.laid]
    return tuple((*case.laid, *p) for p in permutations(rest, added))


def _wins(case: Case, stack: tuple[str, ...]) -> bool:
    return reading(case, Plan(stack)).status == "answered"


def bottles(case: Case) -> tuple[tuple[str, ...], ...]:
    """Every bottle of `case`, in the order the case lists its items."""
    return _stacks(case, case.layers - len(case.laid))


def winners(case: Case) -> tuple[tuple[str, ...], ...]:
    """The bottles of `case` that call."""
    return tuple(b for b in bottles(case) if _wins(case, b))


def side_winners(case: Case) -> tuple[tuple[str, ...], ...]:
    """Every stack of `case`, at any height up to its `layers`, that seals with its side; empty when it names none."""
    if case.side is None:
        return ()
    stacks = (s for h in range(1, case.layers - len(case.laid) + 1) for s in _stacks(case, h))
    return tuple(s for s in stacks if with_side(case, reading(case, Plan(s))))


def fewest_layers(case: Case) -> int | None:
    """The fewest layers added on top of the laid ones that any stack which calls uses, at any height; None when none calls."""
    rest = len(case.items) - len(case.laid)
    return next((h for h in range(1, rest + 1) if any(_wins(case, s) for s in _stacks(case, h))), None)


def check_case(case: Case) -> Check:
    """Run the checks (module docstring) on `case`."""
    every = bottles(case)
    won = tuple(b for b in every if _wins(case, b))
    share = len(won) / len(every)
    fewest = fewest_layers(case)
    failures = tuple(code for code, bad in (
        (NO_WINNER, not won),
        (SHORTCUT_GUESS, share > MAX_WIN_SHARE),
        (LAYERS_TO_SPARE, fewest is not None and case.layers - len(case.laid) > fewest),
        (UNREACHABLE_SIDE, case.side is not None and not side_winners(case)),
    ) if bad)
    guided = check_guide(case, case.guide) if case.guide is not None else ()
    return Check(every, won, share, failures + guided)


def _lights(case: Case, item: str) -> tuple[Piece, ...]:
    return (Piece("item", item), *(Piece("subject", s) for s in case.item(item).calls))


def walk(case: Case, everyday: bool = False) -> Guide | None:
    """The guided First `case` plays when it authors none: its winning bottle that lists first on the board (every winner
    is `layers` tall, so the fewest-layers rule never decides), a step per layer the player adds (not the laid ones) and then the seal, each layer's `why` what that
    layer makes once the bottle is done (`finished`; `everyday` reads it as what the crock catches). None when no bottle wins. It has no closing line."""
    order = {i.id: n for n, i in enumerate(case.items)}
    won = winners(case)
    if not won:
        return None
    best = min(won, key=lambda w: (len(w), tuple(order[x] for x in w)))
    made = finished(case, best, everyday)
    steps = tuple(Step(Add(x), _lights(case, x), PUT_IN, DONE + made[x]) for x in best[len(case.laid):])
    return Guide((*steps, Step(Seal(), tuple(Piece("subject", s) for s in case.goal.comes), SEAL, LAST_WHY)), "")
