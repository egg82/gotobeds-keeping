"""The forgetting solver, and the check every authored case runs through in CI (`check_case`).

A *plan* is one choice of herb to light, herb to wet (or none) and tie to cut (or none) that the rules allow. A plan
*wins* when lighting it forgets. Its price is the herbs it burns, a memory of the worker's each.

`check_case` returns every failure, in this order, each against a named constant (tuning numbers, set here and nowhere
else). The reason is docs/decisions/teaching.md, "Minigames teach by trying, not by text": a case is a puzzle that
reading the fire solves and lighting blindly does not, whose winners differ in something the player cares about, and a
memory wasted shows.

1. Solvable: at least one plan wins. Failure: `no_winner`.
2. No shortcut: the winning share of plans is at most `MAX_WIN_SHARE` (the ring threading's). Failure:
   `shortcut_guess`.
3. Every listed verdict can happen: each key of `outcomes` is the verdict of some winning plan. Failure:
   `unreachable_outcome`.
4. The winners differ in what the player cares about: the outcomes name different ids. Failure: `same_outcome`.
5. A guided First, when the case has one, is sound (`guide.check_guide`; its failure code follows), and burns no more
   than the fewest memories the case can be done for, so the First pays exactly the least it can. Failure:
   `guide_dearer`.

`fewest_memories(case)` is the fewest herbs any winning plan burns: what the night's listing says the forgetting costs
at the least.
"""
from dataclasses import dataclass

from ..ring.solver import MAX_WIN_SHARE
from .guide import check_guide, guided_plan
from .model import Case, Plan
from .rules import Reading, reading

NO_WINNER = "no_winner"
SHORTCUT_GUESS = "shortcut_guess"
UNREACHABLE_OUTCOME = "unreachable_outcome"
SAME_OUTCOME = "same_outcome"
GUIDE_DEARER = "guide_dearer"


@dataclass(frozen=True)
class Check:
    """What `check_case` measured. `plans` is every plan; `winners` those that forget; `win_share` winners over plans.
    `failures` holds the codes above, in that order; empty means the case passes."""
    plans: tuple[Plan, ...]
    winners: tuple[Plan, ...]
    win_share: float
    failures: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.failures


def plans(case: Case) -> tuple[Plan, ...]:
    """Every plan of `case`: each herb lit, with each herb that can burn wetted or none, and each tie cut or none."""
    wets = (None, *(h.id for h in case.herbs if h.kind != "moss"))
    cuts = (None, *(t.id for t in case.ties))
    return tuple(Plan(h.id, w, c) for h in case.herbs for w in wets for c in cuts)


_WON: dict[int, tuple[Case, tuple[tuple[Plan, Reading], ...]]] = {}
"""Each case's winning plans by its identity (a case is unhashable): a night's listing and the simulator's players ask
for them at every step, and a case never changes."""


def _won(case: Case) -> tuple[tuple[Plan, Reading], ...]:
    kept = _WON.get(id(case))
    if kept is None or kept[0] is not case:
        kept = (case, tuple((p, r) for p in plans(case) if (r := reading(case, p)).status == "forgotten"))
        _WON[id(case)] = kept
    return kept[1]


def winners(case: Case) -> tuple[Plan, ...]:
    """The plans of `case` that forget."""
    return tuple(p for p, _ in _won(case))


def fewest_memories(case: Case) -> int | None:
    """The fewest herbs any plan that forgets `case` burns; None when none does."""
    return min((len(r.burnt) for _, r in _won(case)), default=None)


def _guide_dearer(case: Case, fewest: int | None) -> bool:
    if case.guide is None or fewest is None:
        return False
    return len(reading(case, guided_plan(case, case.guide)).burnt) > fewest


def check_case(case: Case) -> Check:
    """Run the checks (module docstring) on `case`."""
    every = plans(case)
    won = _won(case)
    share = len(won) / len(every)
    verdicts = {r.verdict for _, r in won}
    fewest = min((len(r.burnt) for _, r in won), default=None)
    failures = tuple(code for code, bad in (
        (NO_WINNER, not won),
        (SHORTCUT_GUESS, share > MAX_WIN_SHARE),
        (UNREACHABLE_OUTCOME, bool(won) and any(v not in verdicts for v in case.outcomes)),
        (SAME_OUTCOME, len(set(case.outcomes.values())) < len(case.outcomes)),
    ) if bad)
    guided = check_guide(case, case.guide) if case.guide is not None else ()
    dearer = (GUIDE_DEARER,) if not guided and _guide_dearer(case, fewest) else ()
    return Check(every, tuple(p for p, _ in won), share, failures + guided + dearer)
