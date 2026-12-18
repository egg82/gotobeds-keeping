"""The forgetting rules: pencil where to light, one herb to wet and one tie to cut, read the fire live, then light the
bundle for real. Pure functions over frozen values.

Fire starts at the lit herb and spreads breadth-first: a reed passes it along every uncut tie, a myrtle only to the herb
its `passes_to` names, and only along an uncut tie. A herb catches unless it is moss or wetted, and a myrtle catches
only from its `catches_from`. A bundle lit where nothing can catch smoulders: nothing burns. The forgetting is

- `unlit` with nothing to light;
- `smoulders` when lit on moss or on the wetted herb;
- `spoiled` when a `spare` herb burns;
- `short` when a `burn` herb does not;
- `forgotten` otherwise, its verdict `wish_kept` or `wish_lost` by whether the case's `wish` burns, else `done`.
"""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Literal

from .model import Case, Plan, Verdict

Status = Literal["unlit", "smoulders", "spoiled", "short", "forgotten"]


class Refused(Exception):
    """A step the rules refuse; nothing changes. `reason`: `unknown_herb`, `unknown_tie`, `never_burns` (wetting
    moss)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Reading:
    """The fire as pencilled. `burnt` is every herb that burns, in the order the fire reaches it; `via[h]` the herb that
    passed fire to `h`; `status` as the module docstring says; `verdict` set only when `forgotten`."""
    burnt: tuple[str, ...]
    via: Mapping[str, str]
    status: Status
    verdict: Verdict | None


@dataclass(frozen=True)
class Outcome:
    """What lighting the bundle did. `forgotten`: `outcome` is the case's authored id for the verdict and `burnt` the
    herbs burnt, one memory of the worker's each. `unforgotten`: the plan does not do the job, nothing burns
    (`outcome` None, `burnt` empty) and the player tries again for nothing."""
    kind: Literal["forgotten", "unforgotten"]
    outcome: str | None
    burnt: tuple[str, ...]


def start(case: Case) -> Plan:
    """Nothing pencilled."""
    return Plan(None, None, None)


def _herb_id(case: Case, herb: str | None) -> str | None:
    if herb is not None and all(h.id != herb for h in case.herbs):
        raise Refused("unknown_herb")
    return herb


def light(case: Case, plan: Plan, herb: str | None) -> Plan:
    """`plan` lit at `herb` instead (None: unlit). Refused: `unknown_herb`."""
    return replace(plan, light=_herb_id(case, herb))


def wet(case: Case, plan: Plan, herb: str | None) -> Plan:
    """`plan` with `herb` the one wetted instead (None: none). Refused: `unknown_herb`, `never_burns` (moss is damp
    already)."""
    if _herb_id(case, herb) is not None and case.herb(herb or "").kind == "moss":
        raise Refused("never_burns")
    return replace(plan, wet=herb)


def cut(case: Case, plan: Plan, tie: str | None) -> Plan:
    """`plan` with `tie` the one cut instead (None: none). Refused: `unknown_tie`."""
    if tie is not None and all(t.id != tie for t in case.ties):
        raise Refused("unknown_tie")
    return replace(plan, cut=tie)


def _catches(case: Case, plan: Plan, herb: str) -> bool:
    return case.herb(herb).kind != "moss" and herb != plan.wet


def unsourced(case: Case) -> tuple[str, ...]:
    """The myrtles whose `catches_from` names a herb that never passes fire to them: a reed passes to every herb tied to it, any
    other herb only to its `passes_to`. Such a myrtle can be lit only by hand."""
    return tuple(h.id for h in case.herbs
                 if h.catches_from is not None and (s := case.herb(h.catches_from)).kind != "reed" and s.passes_to != h.id)


def _next(case: Case, plan: Plan, herb: str) -> list[str]:
    """The herbs `herb`, burning, passes fire toward."""
    ties = [t.herbs for t in case.ties if t.id != plan.cut and herb in t.herbs]
    others = [b if a == herb else a for a, b in ties]
    h = case.herb(herb)
    return others if h.kind == "reed" else [o for o in others if o == h.passes_to]


def burn(case: Case, plan: Plan) -> tuple[tuple[str, ...], Mapping[str, str]]:
    """The herbs `plan` burns, in the order the fire reaches them, and which herb passed fire to each."""
    if plan.light is None or not _catches(case, plan, plan.light):
        return (), MappingProxyType({})
    burnt, queue = [plan.light], [plan.light]
    via: dict[str, str] = {}
    while queue:
        u = queue.pop(0)
        for v in _next(case, plan, u):
            herb = case.herb(v)
            if v in burnt or not _catches(case, plan, v) or (herb.kind == "myrtle" and herb.catches_from != u):
                continue
            burnt.append(v)
            via[v] = u
            queue.append(v)
    return tuple(burnt), MappingProxyType(via)


def reading(case: Case, plan: Plan) -> Reading:
    """The reading of `plan` (module docstring)."""
    burnt, via = burn(case, plan)
    if plan.light is None:
        return Reading(burnt, via, "unlit", None)
    if not burnt:
        return Reading(burnt, via, "smoulders", None)
    if any(s in burnt for s in case.spare):
        return Reading(burnt, via, "spoiled", None)
    if not all(b in burnt for b in case.burn):
        return Reading(burnt, via, "short", None)
    verdict: Verdict = "done" if case.wish is None else "wish_lost" if case.wish in burnt else "wish_kept"
    return Reading(burnt, via, "forgotten", verdict)


def commit(case: Case, plan: Plan) -> Outcome:
    """Light it for real: `forgotten` when the plan's reading is, else `unforgotten` (nothing burns, nothing paid). A
    plan naming a herb or tie the case lacks, or wetting moss, is refused with the step's code."""
    built = cut(case, wet(case, light(case, start(case), plan.light), plan.wet), plan.cut)
    r = reading(case, built)
    if r.verdict is None:
        return Outcome("unforgotten", None, ())
    return Outcome("forgotten", case.outcomes[r.verdict], r.burnt)
