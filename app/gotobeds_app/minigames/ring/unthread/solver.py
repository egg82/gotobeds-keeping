"""The releasing solver, and the check every authored case runs through in CI (`check_case`).

A *plan* is one order of taking charms in play off that the rules allow (an inert charm can't come off, and does
nothing on the cord, so no case can depend on one), followed until no further take is allowed (the
reading is settled, or the hours are spent). A plan *wins* when it releases.

`check_case` returns every failure, in this order, each against a named constant (tuning numbers, set here and nowhere
else). The reason is docs/decisions/teaching.md, "Minigames teach by trying, not by text": a case is a puzzle that
reading the cord solves and taking charms off blindly does not, and an hour wasted shows.

1. Every subject starts held, but those `settled` before: the keeping as it hangs holds all the others. Failure:
   `start_unheld`.
2. Solvable: at least one plan wins. Failure: `no_winner`.
3. No shortcut: the winning share of plans is at most `MAX_WIN_SHARE` (the ring threading's). Failure: `shortcut_guess`.
4. No hour to spare: `hours` is the fewest charms any winning plan takes off, so a wasted hour leaves the plan short.
   Failure: `hours_to_spare`.
5. A guided First, when the case has one, is sound (`guide.check_guide`; its failure code follows).

`fewest_hours(case)` is the fewest charms any winning plan takes off, whatever `case.hours` says: the hours a case
starting from that cord can be given without one to spare.

`one_tap(case)` is the plan a releasing plays in one tap, with no minigame: a case whose winning plans all take off one
charm set (`Check.sets` is 1) has nothing to decide, so it is played for the player, unless it carries a guided First,
which always plays (docs/decisions/teaching.md, "Minigames teach by trying, not by text").
"""
from dataclasses import dataclass, replace
from functools import cache

from ..solver import MAX_WIN_SHARE
from ...walk import DONE, LAST_WHY, TAKE_OFF, UNTHREAD
from .finished import finished
from ..model import Commit, Piece
from .guide import check_guide
from .model import Case, Guide, Step, Take
from .rules import Fate, Pencilled, Status, pencil, pencil_off, reading, start

START_UNHELD = "start_unheld"
NO_WINNER = "no_winner"
SHORTCUT_GUESS = "shortcut_guess"
HOURS_TO_SPARE = "hours_to_spare"


@dataclass(frozen=True)
class Check:
    """What `check_case` measured. `plans` is every plan, as charm ids in the order taken; `winners` those that release;
    `win_share` winners over plans; `sets` how many different charm sets the winners take off, whatever the order.
    `failures` holds the codes above, in that order; empty means the case passes."""
    plans: tuple[tuple[str, ...], ...]
    winners: tuple[tuple[str, ...], ...]
    win_share: float
    failures: tuple[str, ...]
    sets: int

    @property
    def ok(self) -> bool:
        return not self.failures


type _Ends = tuple[tuple[tuple[str, ...], Status], ...]


@cache
def _ended(case: Case) -> _Ends:
    """Every plan of `case` with the status it ends on, in the order the cord lists its charms in play. Two plans with
    the same charms off and the same fates settled read the same from there on, whatever their order, so the plans
    after each such state are grown once."""
    grown: dict[tuple[frozenset[str], frozenset[tuple[str, Fate]]], _Ends] = {}

    def grow(at: Pencilled) -> _Ends:
        if at.reading.status != "open" or len(at.taken) >= case.hours:
            return (((), at.reading.status),)
        key = (frozenset(at.taken), frozenset(at.reading.fates.items()))
        if key not in grown:
            grown[key] = tuple(((c, *rest), status) for c in case.live if c not in at.taken
                               for rest, status in grow(pencil_off(case, at, c)))
        return grown[key]
    return grow(pencil(case))


@cache
def plans(case: Case) -> tuple[tuple[str, ...], ...]:
    """Every plan of `case`, in the order the cord lists its charms in play."""
    return tuple(p for p, _ in _ended(case))


@cache
def winners(case: Case) -> tuple[tuple[str, ...], ...]:
    """The plans of `case` that release."""
    return tuple(p for p, status in _ended(case) if status == "released")


def check_case(case: Case) -> Check:
    """Run the checks (module docstring) on `case`."""
    every = plans(case)
    won = winners(case)
    share = len(won) / len(every)
    failures = tuple(code for code, bad in (
        (START_UNHELD, any(s not in case.settled for s in reading(case, start(case)).fates)),
        (NO_WINNER, not won),
        (SHORTCUT_GUESS, share > MAX_WIN_SHARE),
        (HOURS_TO_SPARE, bool(won) and case.hours > min(len(p) for p in won)),
    ) if bad)
    guided = check_guide(case, case.guide) if case.guide is not None else ()
    return Check(every, won, share, failures + guided, len({frozenset(p) for p in won}))


def one_tap(case: Case) -> tuple[str, ...] | None:
    """The winning plan `case` plays in one tap (module docstring), or None when it plays its minigame: it has a guided
    First, or its winners take off no charm set or more than one."""
    if case.guide is not None:
        return None
    check = check_case(case)
    return check.winners[0] if check.sets == 1 else None


def fewest_hours(case: Case) -> int | None:
    """The fewest charms any plan that releases `case` takes off, at any number of hours; None when none releases."""
    unbounded = replace(case, hours=len(case.charms))
    # Breadth first, one charm deeper each round. Two plans with the same charms off and the same fates settled read
    # the same from there on, whatever their order, so each such state is grown once.
    first = pencil(unbounded)
    status = first.reading.status
    if status != "open" or not case.live:
        return 1 if status == "released" and case.live else None
    frontier = [first]
    for hours in range(1, len(case.live) + 1):
        grown: dict[tuple[frozenset[str], frozenset[tuple[str, Fate]]], Pencilled] = {}
        for at in frontier:
            for c in (c for c in case.live if c not in at.taken):
                after = pencil_off(unbounded, at, c)
                read = after.reading
                if read.status == "released":
                    return hours
                if read.status == "open":
                    grown.setdefault((frozenset(after.taken), frozenset(read.fates.items())), after)
        frontier = list(grown.values())
    return None


def walk(case: Case) -> Guide | None:
    """The guided First `case` plays when it authors none: its releasing plan that takes the fewest charms and, among
    those, lists first by the charms' order on the cord, a step per charm and then the unthreading, each charm's `why`
    what its coming off does once the plan is done (`finished`). None when no plan releases. It has no closing line."""
    order = {c: n for n, c in enumerate(case.live)}
    won = winners(case)
    if not won:
        return None
    best = min(won, key=lambda p: (len(p), tuple(order[c] for c in p)))
    done = finished(case, best)
    steps = tuple(Step(Take(c), (Piece("charm", c),), TAKE_OFF, DONE + done[c]) for c in best)
    return Guide((*steps, Step(Commit(), tuple(Piece("subject", s) for s in case.frees), UNTHREAD, LAST_WHY)), "")
