"""Helpers for the diagnosis contract tests: seeded case data, and oracles written from the docstrings (not the code).

Only the package's exports are used. The oracles restate the documented rules in the plainest way: a brute-force subset
search for `min_reading`, set arithmetic for survivors, so a bug in the package cannot hide in a shared shortcut.
"""
import copy
import random
from itertools import combinations
from typing import Any, Literal

from gotobeds_app.minigames.diagnosis import Case, case_from_data

Mark = Literal["yes", "no"]
Marks = dict[str, Mark]
MARKS: tuple[Mark, Mark] = ("yes", "no")
SEEDS = tuple(range(300))


def random_data(rng: random.Random, max_features: int = 6) -> dict[str, Any]:
    """A valid case dict (the format only; whether it passes `check_case` is left to chance)."""
    nf = rng.randint(1, max_features)
    nc = rng.randint(2, 5)
    nr = rng.randint(1, 5)
    fids = [f"f{i}" for i in range(nf)]
    weights = rng.choice([(4, 4, 1), (3, 3, 2), (5, 5, 0)])
    return {
        "id": f"case{rng.randint(0, 99)}",
        "features": [{"id": f, "name": f"Feature {f}"} for f in fids],
        "conditions": [
            {"id": f"c{i}", "name": f"Cond {i}", "ends": f"ends {i}",
             "has": {f: rng.choices(["yes", "no", "either"], weights)[0] for f in fids}}
            for i in range(nc)
        ],
        "remedies": [{"id": f"r{i}", "name": f"Remedy {i}", "outcome": f"o{rng.randint(0, nr)}"} for i in range(nr)],
        "treats": {f"c{i}": rng.sample([f"r{j}" for j in range(nr)], rng.randint(0, min(nr, 4))) for i in range(nc)},
        "truth": {f: rng.choice(["yes", "no"]) for f in fids},
    }


def random_case(seed: int, max_features: int = 6) -> Case:
    return case_from_data(random_data(random.Random(seed), max_features))


def marks_of(case: Case, rng: random.Random) -> Marks:
    """A random partial marking of the case's features, ignoring the truth."""
    return {f.id: rng.choice(MARKS) for f in case.features if rng.random() < 0.6}


def survivors_oracle(case: Case, marks: Marks) -> tuple[str, ...]:
    return tuple(
        c.id for c in case.conditions
        if not any(m in ("yes", "no") and c.has[f] not in ("either", m) for f, m in marks.items())
    )


def clashes_oracle(case: Case, cid: str, marks: Marks) -> tuple[str, ...]:
    has = case.condition(cid).has
    return tuple(f.id for f in case.features if f.id in marks and has[f.id] not in ("either", marks[f.id]))


def standing_oracle(case: Case) -> tuple[str, ...]:
    return survivors_oracle(case, dict(case.truth))


def winners_oracle(case: Case) -> list[tuple[str, str]]:
    return [(c, r) for c in standing_oracle(case) for r in case.treats[c]]


def min_reading_oracle(case: Case) -> int:
    target = set(standing_oracle(case))
    ids = [f.id for f in case.features]
    for size in range(len(ids) + 1):
        for subset in combinations(ids, size):
            if set(survivors_oracle(case, {f: case.truth[f] for f in subset})) == target:
                return size
    raise AssertionError("the full truth always works")


def required_reading(case: Case) -> int:
    """ceil(0.4 * features), in integers."""
    return -(-2 * len(case.features) // 5)


def failures_oracle(case: Case) -> tuple[str, ...]:
    """The documented failure codes in documented order. `same_outcome` is judged only for a single standing condition."""
    standing = standing_oracle(case)
    won = winners_oracle(case)
    coherent = sum(len(v) for v in case.treats.values())
    out: list[str] = []
    if not standing:
        out.append("no_condition")
    if len(standing) > 1:
        out.append("many_conditions")
    if not won:
        out.append("no_winner")
    if len(won) > 3:
        out.append("too_many_winners")
    if min_reading_oracle(case) < required_reading(case):
        out.append("shortcut_reading")
    if coherent and 2 * len(won) > coherent:
        out.append("shortcut_guess")
    if len(standing) == 1 and same_outcome_oracle(case):
        out.append("same_outcome")
    return tuple(out)


def same_outcome_oracle(case: Case) -> list[tuple[str, str]]:
    won = winners_oracle(case)
    outcome = {r.id: r.outcome for r in case.remedies}
    return [w for w in won if sum(outcome[x[1]] == outcome[w[1]] for x in won) > 1]


def mutated(data: dict[str, Any], path: list[Any], value: Any) -> dict[str, Any]:
    """A deep copy of `data` with the item at `path` replaced (`value` of `...` deletes a dict key)."""
    out = copy.deepcopy(data)
    node = out
    for step in path[:-1]:
        node = node[step]
    if value is ...:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return out
