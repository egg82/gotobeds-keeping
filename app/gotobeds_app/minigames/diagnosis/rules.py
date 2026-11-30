"""The diagnosis rules: pencil marks, read the table live, then commit. Pure functions over frozen values."""
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Literal

from .model import MARKS, Case, Condition, Mark, Plan, freeze, mark_of

Kind = Literal["fizzled", "worsened", "cured"]


class Refused(Exception):
    """A step the rules refuse; `reason` is a code: `unknown_feature`, `bad_mark`, `unknown_condition`,
    `unknown_remedy` or `incomplete_plan`. A refused step changes nothing."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Reading:
    """The live table. `ruled_out[condition id]` lists the feature ids whose mark disagrees with that condition (case
    feature order); only conditions with at least one clash appear. `surviving` is every other condition id, in case
    order."""
    ruled_out: Mapping[str, tuple[str, ...]]
    surviving: tuple[str, ...]


@dataclass(frozen=True)
class Outcome:
    """What committing a plan did. `fizzled`: the grimoire says that remedy does not treat that condition, nothing was
    given and nothing was paid (a retry). `cured`: the condition is one the customer's truth leaves standing and the
    grimoire says the remedy treats it. `worsened`: given and paid for, but the condition is not one the truth leaves
    standing (the case is spent). `cost` is what was paid, by kind: empty when fizzled."""
    kind: Kind
    condition: str
    remedy: str
    cost: Mapping[str, int] = field(default_factory=dict[str, int])

    def __post_init__(self) -> None:
        object.__setattr__(self, "cost", freeze(self.cost))


def clashes(condition: Condition, marks: Mapping[str, Mark], feature_ids: tuple[str, ...]) -> tuple[str, ...]:
    """The features (in the order given) marked yes or no where `condition` shows the other; `"either"` and an
    unmarked feature never clash."""
    return tuple(f for f in feature_ids if f in marks and condition.has[f] not in ("either", marks[f]))


def survivors(case: Case, marks: Mapping[str, Mark]) -> tuple[str, ...]:
    """The condition ids no mark in `marks` rules out, in case order."""
    ids = tuple(f.id for f in case.features)
    return tuple(c.id for c in case.conditions if not clashes(c, marks, ids))


def reading(case: Case, plan: Plan) -> Reading:
    """The live reading of `plan`'s marks. It does not look at the chosen condition or remedy, and a ruled-out
    condition may still be chosen and committed: a mark is the player's claim, and nothing checks it against the truth."""
    ids = tuple(f.id for f in case.features)
    out = {c.id: bad for c in case.conditions if (bad := clashes(c, plan.marks, ids))}
    return Reading(out, tuple(c.id for c in case.conditions if c.id not in out))


def pencil(case: Case, plan: Plan, feature: str, mark: str | None) -> Plan:
    """`plan` with `feature` marked `"yes"` or `"no"`, or its mark cleared when `mark` is None. Refused:
    `unknown_feature`, `bad_mark`."""
    if feature not in {f.id for f in case.features}:
        raise Refused("unknown_feature")
    marks = dict(plan.marks)
    if mark is None:
        marks.pop(feature, None)
    elif mark in MARKS:
        marks[feature] = mark_of(mark)
    else:
        raise Refused("bad_mark")
    return replace(plan, marks=marks)


def pick_condition(case: Case, plan: Plan, condition: str | None) -> Plan:
    """`plan` naming `condition` (None clears it). Refused: `unknown_condition`."""
    if condition is not None and condition not in {c.id for c in case.conditions}:
        raise Refused("unknown_condition")
    return replace(plan, condition=condition)


def pick_remedy(case: Case, plan: Plan, remedy: str | None) -> Plan:
    """`plan` giving `remedy` (None clears it). Refused: `unknown_remedy`."""
    if remedy is not None and remedy not in {r.id for r in case.remedies}:
        raise Refused("unknown_remedy")
    return replace(plan, remedy=remedy)


def commit(case: Case, plan: Plan) -> Outcome:
    """Pay for and give the plan's remedy for its condition. Refused: `incomplete_plan` when either is unset. The marks
    play no part: they are for reading the table, not for the verdict."""
    if plan.condition is None or plan.remedy is None:
        raise Refused("incomplete_plan")
    if plan.remedy not in case.treats[plan.condition]:
        return Outcome("fizzled", plan.condition, plan.remedy)
    cost = case.remedy(plan.remedy).cost
    kind: Kind = "cured" if plan.condition in survivors(case, case.truth) else "worsened"
    return Outcome(kind, plan.condition, plan.remedy, cost)
