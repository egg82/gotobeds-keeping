"""The solver, and the check every authored case runs through in CI (`check_case`).

A case's *winning answers* are the (condition, remedy) pairs where the condition is one the customer's truth marks
leave standing (`survivors(case, case.truth)`) and the grimoire says the remedy treats it. Those are exactly the plans
`commit` reports as `cured`; `winners` lists them in condition order, then the order `treats` gives remedies.

`check_case` measures three things, each against a named constant (tuning numbers, set here and nowhere else), and
returns every failure, not just the first. The reason for the three is docs/decisions.md, "Minigames teach by trying,
not by text": a case is a puzzle with a few good answers, which reading the table finds and guessing does not, and
which are a real choice.

1. Few winning answers: `len(winners)` is at least 1 and at most `MAX_WINNERS`. Failures: `no_winner`,
   `too_many_winners`. (None means unsolvable; many means the table is not deciding anything.)
2. No shortcut, two measures:
   - Reading is needed. `min_reading` is the fewest of the customer's true marks (a subset of `case.truth`) whose
     survivors equal those of the full truth. It must be at least `ceil(MIN_READING_SHARE * number of features)`, so a
     bigger table cannot be cracked from one lucky mark. Failure: `shortcut_reading`.
   - Guessing does not pay. `blind_share` is winners divided by coherent answers (every (condition, remedy) the
     grimoire accepts, which is what a player guessing past the table can commit without a fizzle). It must be at
     most `MAX_BLIND_SHARE`. Failure: `shortcut_guess`.
3. The winners differ in something the player cares about: what the working costs (`Remedy.cost`, by kind). Winner A
   dominates winner B when, for every cost kind (a missing kind counts 0), A costs no more than B. Identical costs
   dominate each other, so two winners that cost the same both fail. A winner that another winner dominates is a
   non-choice (the decisions doc asks that winners differ in something the player cares about); with two or more
   winners every one must be undominated, and a lone winner passes. Failure: `dominated_winner`; `Verdict.dominated`
   lists those answers.
"""
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import combinations
from math import ceil

from .model import Case
from .rules import survivors

MAX_WINNERS = 3
MIN_READING_SHARE = 0.4
MAX_BLIND_SHARE = 0.5

NO_WINNER = "no_winner"
TOO_MANY_WINNERS = "too_many_winners"
SHORTCUT_READING = "shortcut_reading"
SHORTCUT_GUESS = "shortcut_guess"
DOMINATED_WINNER = "dominated_winner"


@dataclass(frozen=True)
class Answer:
    """One (condition id, remedy id) a player can commit."""
    condition: str
    remedy: str


@dataclass(frozen=True)
class Verdict:
    """What `check_case` measured and which checks failed (`failures` holds the codes above, in that order; empty
    means the case passes). `blind_share` is 0.0 when the grimoire accepts no answer at all."""
    winners: tuple[Answer, ...]
    min_reading: int
    required_reading: int
    blind_share: float
    dominated: tuple[Answer, ...]
    failures: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.failures


def winners(case: Case) -> tuple[Answer, ...]:
    """Every winning answer of `case`."""
    standing = survivors(case, case.truth)
    return tuple(Answer(c, r) for c in standing for r in case.treats[c])


def coherent_count(case: Case) -> int:
    """How many (condition, remedy) pairs the grimoire accepts."""
    return sum(len(case.treats[c.id]) for c in case.conditions)


def min_reading(case: Case) -> int:
    """The fewest true marks that leave the same conditions standing as all of them (0 when no mark is needed)."""
    target = survivors(case, case.truth)
    ids = [f.id for f in case.features]
    for k in range(len(ids) + 1):
        for pick in combinations(ids, k):
            if survivors(case, {f: case.truth[f] for f in pick}) == target:
                return k
    return len(ids)


def _no_dearer(a: Mapping[str, int], b: Mapping[str, int]) -> bool:
    return all(a.get(k, 0) <= b.get(k, 0) for k in set(a) | set(b))


def dominated_winners(case: Case, won: tuple[Answer, ...]) -> tuple[Answer, ...]:
    """The winners another winner costs no more than in every kind (identical costs dominate each other: both are
    listed). Empty for a lone winner."""
    cost = {a: case.remedy(a.remedy).cost for a in won}
    return tuple(a for a in won if any(b is not a and _no_dearer(cost[b], cost[a]) for b in won))


def check_case(case: Case) -> Verdict:
    """Run the three checks (module docstring) on `case`."""
    won = winners(case)
    needed = ceil(MIN_READING_SHARE * len(case.features))
    read = min_reading(case)
    coherent = coherent_count(case)
    share = len(won) / coherent if coherent else 0.0
    dominated = dominated_winners(case, won)
    failures = tuple(code for code, bad in (
        (NO_WINNER, not won),
        (TOO_MANY_WINNERS, len(won) > MAX_WINNERS),
        (SHORTCUT_READING, read < needed),
        (SHORTCUT_GUESS, share > MAX_BLIND_SHARE),
        (DOMINATED_WINNER, bool(dominated)),
    ) if bad)
    return Verdict(won, read, needed, share, dominated, failures)
