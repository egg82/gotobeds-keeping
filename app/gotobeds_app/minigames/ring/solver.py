"""The solver, and the check every authored case runs through in CI (`check_case`).

A *ring* is one way to fill every place from the case's charms. Rings that differ only by turning or flipping the cord
are the same keeping (the reading depends only on who sits beside whom), so the solver counts each such class once,
named by its canonical form: the least of its turnings and flippings (an open thread, `Case.open`, cannot be turned, so
it is the lesser of the ring and its reverse). A ring *wins* when tying it off holds.

`check_case` returns every failure, in this order, each against a named constant (tuning numbers, set here and nowhere
else). The reason is docs/decisions/teaching.md, "Minigames teach by trying, not by text": a case is a puzzle that
reading the ring solves and filling it blindly does not, and whose winners differ in something the player cares about.

1. Solvable: at least one ring wins. Failure: `no_winner`.
2. No shortcut: the winning share of rings is at most `MAX_WIN_SHARE`. Failure: `shortcut_guess`.
3. Every listed hold can happen: each verdict in `holds` is the reading of some ring. Failure: `unreachable_hold`.
4. The winners differ in what the player cares about: the holds name different `outcome` ids. Failure:
   `same_outcome`.
5. A guided First, when the case has one, is sound (`guide.check_guide`; its failure code follows).
"""
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import permutations

from .guide import check_guide
from .model import Case, Plan, Verdict
from .rules import reading

MAX_WIN_SHARE = 0.4

NO_WINNER = "no_winner"
SHORTCUT_GUESS = "shortcut_guess"
UNREACHABLE_HOLD = "unreachable_hold"
SAME_OUTCOME = "same_outcome"


@dataclass(frozen=True)
class Ring:
    """One class of full rings: its canonical charm order and the goal's verdict."""
    charms: tuple[str, ...]
    verdict: Verdict


@dataclass(frozen=True)
class Check:
    """What `check_case` measured. `rings` is every class in canonical order; `winners` those that hold; `win_share`
    winners over rings. `failures` holds the codes above, in that order; empty means the case passes."""
    rings: tuple[Ring, ...]
    winners: tuple[Ring, ...]
    win_share: float
    failures: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.failures


def canonical(ring: tuple[str, ...], closed: bool = True) -> tuple[str, ...]:
    """The least of `ring`'s turnings and flippings; of the ring and its reverse when not `closed`."""
    if not closed:
        return min(ring, ring[::-1])
    n = len(ring)
    return min(r[k:] + r[:k] for r in (ring, ring[::-1]) for k in range(n))


def _fillings(case: Case) -> Iterator[tuple[str, ...]]:
    yield from permutations([c.id for c in case.charms], case.places)


def rings(case: Case) -> tuple[Ring, ...]:
    """Every distinct full ring of `case` with its verdict, in canonical order."""
    seen: dict[tuple[str, ...], Verdict] = {}
    for filling in _fillings(case):
        key = canonical(filling, not case.open)
        if key not in seen:
            seen[key] = reading(case, Plan(key)).verdict
    return tuple(Ring(k, seen[k]) for k in sorted(seen))


def winners(case: Case) -> tuple[Ring, ...]:
    """The rings of `case` that hold."""
    return tuple(r for r in rings(case) if r.verdict in case.holds)


def check_case(case: Case) -> Check:
    """Run the checks (module docstring) on `case`."""
    every = rings(case)
    won = tuple(r for r in every if r.verdict in case.holds)
    share = len(won) / len(every)
    reached = {r.verdict for r in every}
    outcomes = list(case.holds.values())
    failures = tuple(code for code, bad in (
        (NO_WINNER, not won),
        (SHORTCUT_GUESS, share > MAX_WIN_SHARE),
        (UNREACHABLE_HOLD, any(v not in reached for v in case.holds)),
        (SAME_OUTCOME, len(set(outcomes)) < len(outcomes)),
    ) if bad)
    guided = check_guide(case, case.guide) if case.guide is not None else ()
    return Check(every, won, share, failures + guided)
