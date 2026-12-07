"""The solver, and the check every authored case runs through in CI (`check_case`).

A case has ONE true condition, or TWO when it is a `dilemma`: the ones the customer's truth marks leave standing
(`survivors(case, case.truth)`). Its *winning answers* are the (condition, remedy) pairs where the condition is a true
one and the grimoire says the remedy treats it. Those are exactly the plans `commit` reports as `cured`; `winners` lists
them by standing condition in case order, then in the order `treats` gives remedies.

`check_case` measures five things, each against a named constant (tuning numbers, set here and nowhere else), and
returns every failure, not just the first, in the order listed. The reason is docs/decisions/teaching.md, "Minigames
teach by trying, not by text": a case is a puzzle with one true condition and a few good remedies, which reading the
table finds and guessing does not, and which are a real choice. A dilemma is the one exception the content marks: two
true conditions, so the reading narrows it to a choice between two right answers.

1. The true conditions: the truth leaves exactly `Case.standing_wanted` conditions standing (one, or two for a
   dilemma). Failures: `no_condition` (none stands; a case with no winner also fails `no_winner`), `many_conditions`
   (more stand than that; `Verdict.standing` lists them) and `lone_condition` (a dilemma with only one standing).
2. Few winning answers: `len(winners)` is at least 1 and at most `MAX_WINNERS`, the remedies that cure the one true
   condition. Failures: `no_winner`, `too_many_winners`.
3. No shortcut, two measures:
   - Reading is needed. `min_reading` is the fewest of the customer's true marks (a subset of `case.truth`) whose
     survivors equal those of the full truth. It must be at least `ceil(MIN_READING_SHARE * number of features)`, so a
     bigger table cannot be cracked from one lucky mark. Failure: `shortcut_reading`.
   - Guessing does not pay. `blind_share` is winners divided by coherent answers (every (condition, remedy) the
     grimoire accepts, which is what a player guessing past the table can commit without a fizzle). It must be at
     most `MAX_BLIND_SHARE`. Failure: `shortcut_guess`.
4. The winners differ in something the player cares about: the story consequence. With two or more winners, the
   `outcome` ids of their remedies must all differ; every winner whose outcome id another winner shares is listed in
   `Verdict.same_outcome` (in winner order) and the failure is `same_outcome`. A lone winner passes.
5. A row whose evidence is a past record is never the only evidence: the truth of the features without a `family` leaves
   the same conditions standing as the whole truth, since that record can read "Not seen to" or be missing. Failure:
   `family_needed`.
"""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from math import ceil

from .model import Case, Mark
from .rules import survivors

MAX_WINNERS = 3
MIN_READING_SHARE = 0.4
MAX_BLIND_SHARE = 0.5

NO_CONDITION = "no_condition"
MANY_CONDITIONS = "many_conditions"
LONE_CONDITION = "lone_condition"
NO_WINNER = "no_winner"
TOO_MANY_WINNERS = "too_many_winners"
SHORTCUT_READING = "shortcut_reading"
SHORTCUT_GUESS = "shortcut_guess"
SAME_OUTCOME = "same_outcome"
FAMILY_NEEDED = "family_needed"


@dataclass(frozen=True)
class Answer:
    """One (condition id, remedy id) a player can commit."""
    condition: str
    remedy: str


@dataclass(frozen=True)
class Verdict:
    """What `check_case` measured and which checks failed (`failures` holds the codes above, in that order; empty
    means the case passes). `standing` is the condition ids the truth leaves standing, in case order. `blind_share`
    is 0.0 when the grimoire accepts no answer at all."""
    standing: tuple[str, ...]
    winners: tuple[Answer, ...]
    min_reading: int
    required_reading: int
    blind_share: float
    same_outcome: tuple[Answer, ...]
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


def same_outcome_winners(case: Case, won: tuple[Answer, ...]) -> tuple[Answer, ...]:
    """The winners whose remedy's outcome id another winner's remedy shares. Empty for a lone winner."""
    seen = Counter(case.remedy(a.remedy).outcome for a in won)
    return tuple(a for a in won if seen[case.remedy(a.remedy).outcome] > 1)


def family_needed(case: Case) -> bool:
    """The rows naming a case family are needed: without their truth, other conditions stand than with it."""
    told: dict[str, Mark] = {f.id: case.truth[f.id] for f in case.features if f.family is None}
    return len(told) < len(case.features) and survivors(case, told) != survivors(case, case.truth)


def check_case(case: Case) -> Verdict:
    """Run the five checks (module docstring) on `case`."""
    standing = survivors(case, case.truth)
    won = winners(case)
    needed = ceil(MIN_READING_SHARE * len(case.features))
    read = min_reading(case)
    coherent = coherent_count(case)
    share = len(won) / coherent if coherent else 0.0
    same = same_outcome_winners(case, won)
    failures = tuple(code for code, bad in (
        (NO_CONDITION, not standing),
        (MANY_CONDITIONS, len(standing) > case.standing_wanted),
        (LONE_CONDITION, 0 < len(standing) < case.standing_wanted),
        (NO_WINNER, not won),
        (TOO_MANY_WINNERS, len(won) > MAX_WINNERS),
        (SHORTCUT_READING, read < needed),
        (SHORTCUT_GUESS, share > MAX_BLIND_SHARE),
        (SAME_OUTCOME, bool(same)),
        (FAMILY_NEEDED, family_needed(case)),
    ) if bad)
    return Verdict(standing, won, read, needed, share, same, failures)
