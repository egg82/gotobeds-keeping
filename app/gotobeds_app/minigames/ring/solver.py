"""The solver, and the check every authored case runs through in CI (`check_case`).

A *ring* is one way to fill every place from the case's charms. Rings that differ only by turning or flipping the cord
are the same keeping (the reading depends only on who sits beside whom), so the solver counts each such class once,
named by its canonical form: the least of its turnings and flippings (an open thread, `Case.open`, cannot be turned, so
it is the lesser of the ring and its reverse). A ring *wins* when tying it off holds; a winner is *clean*, or wins with
the side effect when it holds the case's side subject too (`Case.side`).

`check_case` returns every failure, in this order, each against a named constant (tuning numbers, set here and nowhere
else). The reason is docs/decisions/teaching.md, "Minigames teach by trying, not by text": a case is a puzzle that
reading the ring solves and filling it blindly does not, and whose winners differ in something the player cares about.

1. Solvable: at least one ring wins clean, so a side effect is never forced. Failure: `no_winner`.
2. No shortcut: the share of rings that win clean is at most `MAX_WIN_SHARE` (docs/decisions/workings.md, "A working
   may win with a side effect": the side effect costs more, so it is no shortcut). Failure: `shortcut_guess`.
3. Every listed hold can happen: each verdict in `holds` is the reading of some ring, and a verdict split on rooting
   (`Case.rooted`) is the reading of a ring that roots the goal and of one that does not. Failure: `unreachable_hold`.
4. The winners differ in what the player cares about: the holds, the rooted ties' and the side's name different
   `outcome` ids.
   Failure: `same_outcome`.
5. A side effect can happen: some ring wins with it. Failure: `unreachable_side`.
6. A guided First, when the case has one, is sound (`guide.check_guide`; its failure code follows).
"""
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import permutations

from ..walk import DONE, FILLER_WHY, LAST_WHY, THREAD, TIE_OFF
from .finished import finished
from .guide import check_guide
from .model import Case, Charm, Commit, Guide, Piece, Place, Plan, Step, Verdict
from .rules import reading, with_side

MAX_WIN_SHARE = 0.4

NO_WINNER = "no_winner"
SHORTCUT_GUESS = "shortcut_guess"
UNREACHABLE_HOLD = "unreachable_hold"
SAME_OUTCOME = "same_outcome"
UNREACHABLE_SIDE = "unreachable_side"


@dataclass(frozen=True)
class Ring:
    """One class of full rings: its canonical charm order, the goal's verdict, whether it holds the case's side
    subject (`rules.with_side`) and whether it roots the goal (`SubjectReading.rooted`)."""
    charms: tuple[str, ...]
    verdict: Verdict
    side: bool = False
    rooted: bool = False


@dataclass(frozen=True)
class Check:
    """What `check_case` measured. `rings` is every class in canonical order; `winners` those that hold; `win_share`
    clean winners over rings. `failures` holds the codes above, in that order; empty means the case passes."""
    rings: tuple[Ring, ...]
    winners: tuple[Ring, ...]
    win_share: float
    failures: tuple[str, ...]

    @property
    def clean(self) -> tuple[Ring, ...]:
        """The winners with no side effect."""
        return tuple(r for r in self.winners if not r.side)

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
    seen: dict[tuple[str, ...], Ring] = {}
    for filling in _fillings(case):
        key = canonical(filling, not case.open)
        if key not in seen:
            read = reading(case, Plan(key))
            seen[key] = Ring(key, read.verdict, with_side(case, read), read.subjects[case.goal].rooted)
    return tuple(seen[k] for k in sorted(seen))


def winners(case: Case) -> tuple[Ring, ...]:
    """The rings of `case` that hold."""
    return tuple(r for r in rings(case) if r.verdict in case.holds)


def check_case(case: Case) -> Check:
    """Run the checks (module docstring) on `case`."""
    every = rings(case)
    won = tuple(r for r in every if r.verdict in case.holds)
    clean = [r for r in won if not r.side]
    share = len(clean) / len(every)
    reached = {(r.verdict, r.rooted) for r in every}
    outcomes = list(case.outcomes)
    failures = tuple(code for code, bad in (
        (NO_WINNER, not clean),
        (SHORTCUT_GUESS, share > MAX_WIN_SHARE),
        (UNREACHABLE_HOLD, any(not {(v, True), (v, False)} & reached for v in case.holds)
         or any(not {(v, True), (v, False)} <= reached for v in case.rooted)),
        (SAME_OUTCOME, len(set(outcomes)) < len(outcomes)),
        (UNREACHABLE_SIDE, case.side is not None and len(clean) == len(won)),
    ) if bad)
    guided = check_guide(case, case.guide) if case.guide is not None else ()
    return Check(every, won, share, failures + guided)


def _lights(charm: Charm) -> tuple[Piece, ...]:
    return (Piece("charm", charm.id), *((Piece("subject", charm.names),) if charm.names is not None else ()))


def walk(case: Case) -> Guide | None:
    """The guided First `case` plays when it authors none: the holding ring, without its side effect, in which the most charms do something and that lists first by
    the charms' order on the board, each charm threaded in its place in turn and then the tie-off, each charm's `why` what it
    does once the ring is done (`finished`; a charm that acts on nothing in every winner only fills its place). None when no ring holds clean. It has no closing line."""
    order = {c.id: n for n, c in enumerate(case.charms)}
    clean = [r for r in winners(case) if not r.side]
    if not clean:
        return None
    best = min(clean, key=lambda r: (len(r.charms) - len(finished(case, r.charms)), tuple(order[c] for c in r.charms)))
    named = {c.id: c for c in case.charms}
    done = finished(case, best.charms)
    why = {c: DONE + (done[c] if c in done else FILLER_WHY.format(named[c].name)) for c in best.charms}
    steps = tuple(Step(Place(c, at), _lights(named[c]), THREAD, why[c]) for at, c in enumerate(best.charms))
    return Guide((*steps, Step(Commit(), (Piece("subject", case.goal),), TIE_OFF, LAST_WHY)), "")
