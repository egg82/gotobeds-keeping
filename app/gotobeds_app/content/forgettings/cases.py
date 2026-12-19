"""The content's forgetting cases (`data/workings/forgettings.json`, a list in the case format of `minigames.forget.case_from_data`),
their checks, and each case as the engine's `Forgetting`: the only place the two meet.

`check_forgettings(content, forgettings)`: `case_fails` at `forgettings.<case id>` for a case `forget.check_case` does
not pass, detail its failure codes; `thread_crosses_card` at the same path for a case whose thread runs through a
card it does not tie or whose knot lands on one, at the phone's width or the desktop's, detail each as
`<width>:<tie id>:<herb id>`; `catches_unsourced` at `forgettings.<case id>.herbs[j].catches_from` for a myrtle that catches from a herb
that never passes fire to it (a reed passes to every herb tied to it, any other herb only to its `passes_to`); `unknown_id` at `forgettings.<case id>.herbs[j].ingredient` for an ingredient content
does not have and `not_herb_bed` there for one the herb bed does not grow (binding the herb spends it); `smoke_twin` at the same path for a smoke that shares an answer shape with an earlier one
(`shapes.py`), detail that smoke's id then the shapes; then per visit reply naming `forgets`, `unknown_id` at
`visits[i].on_outcome.<k>.forgets` for a case not here, `everyday_forgotten` there for a smoke (a smoke is burnt at the counter,
never at night) and `owes_without_due` there when the visit has no `due_in_days`; per reply whose `daylight` form is a
`smoke` of a case here: `not_smoke` at `.daylight.case` when the case holds memories, `outcome_mismatch` there when `<k>` is
not one of its outcomes (the result a smoke records is the reply's key), and, at the first reply naming the case,
`outcome_unreplied`, detail the outcome, for an outcome of the case (a wish's kept and lost) no reply of the visit is keyed
on."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, TypeGuard

from ...engine import MISS, Called, Content, ContentFormatError, Forgotten, Refused
from ...minigames import forget
from ..problem import Problem
from .shapes import twins


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def forgettings_from_data(data: Any) -> dict[str, forget.Case]:
    """Each case in the list `data` by id. `ContentFormatError` at `forgettings`, or at `forgettings[i]` plus the case
    format's own path, with its reason; `duplicate_id` at `forgettings[i].id`."""
    if not _is_list(data):
        raise ContentFormatError("forgettings", "bad_type")
    out: dict[str, forget.Case] = {}
    for i, entry in enumerate(data):
        try:
            case = forget.case_from_data(entry)
        except forget.CaseFormatError as e:
            raise ContentFormatError(f"forgettings[{i}].{e.where}" if e.where else f"forgettings[{i}]", e.reason) from None
        if case.id in out:
            raise ContentFormatError(f"forgettings[{i}].id", "duplicate_id")
        out[case.id] = case
    return out


def _ingredients(content: Content, case: forget.Case) -> Iterator[Problem]:
    bed = {x.id for x in content.ingredients if any(s.kind == "herb_bed" for s in x.supplies)}
    known = {x.id for x in content.ingredients}
    for j, h in enumerate(case.herbs):
        if h.ingredient is not None and h.ingredient not in bed:
            yield Problem(f"forgettings.{case.id}.herbs[{j}].ingredient", "not_herb_bed" if h.ingredient in known else "unknown_id")


def _problems(content: Content, forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    for case_id, case in forgettings.items():
        yield from _ingredients(content, case)
        if not (verdict := forget.check_case(case)).ok:
            yield Problem(f"forgettings.{case_id}", "case_fails", verdict.failures)
        for j, h in enumerate(case.herbs):
            if h.id in forget.unsourced(case):
                yield Problem(f"forgettings.{case_id}.herbs[{j}].catches_from", "catches_unsourced")
        if found := forget.layout.crossings({h.id: h.at for h in case.herbs}, [(t.id, *t.herbs) for t in case.ties]):
            yield Problem(f"forgettings.{case_id}", "thread_crosses_card", tuple(found))
    for later, earlier, shared in twins({k: c for k, c in forgettings.items() if c.smoke}):
        yield Problem(f"forgettings.{later}", "smoke_twin", (earlier, *map(str, shared)))
    yield from _replies(content, forgettings)


def _replies(content: Content, forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    for i, v in enumerate(content.visits):
        for k, reply in v.on_outcome.items():
            if reply.forgets is not None:
                where = f"visits[{i}].on_outcome.{k}.forgets"
                if reply.forgets not in forgettings:
                    yield Problem(where, "unknown_id")
                elif forgettings[reply.forgets].smoke:
                    yield Problem(where, "everyday_forgotten")
                if v.due_in_days is None:
                    yield Problem(where, "owes_without_due")
            form = reply.daylight
            case = forgettings.get(form.case) if form is not None and form.kind == "smoke" else None
            if case is not None and not case.smoke:
                yield Problem(f"visits[{i}].on_outcome.{k}.daylight.case", "not_smoke")
            if case is None:
                continue
            where = f"visits[{i}].on_outcome.{k}.daylight.case"
            if k not in case.outcomes.values():
                yield Problem(where, "outcome_mismatch")
            first = next(o for o, r in v.on_outcome.items() if r.daylight is not None and r.daylight.kind == "smoke"
                         and r.daylight.case == case.id)
            if k == first:
                yield from (Problem(where, "outcome_unreplied", (o,)) for o in case.outcomes.values() if o not in v.on_outcome)


def check_forgettings(content: Content, forgettings: Mapping[str, forget.Case]) -> tuple[Problem, ...]:
    return tuple(_problems(content, forgettings))


@dataclass(frozen=True)
class HearthForgetting:
    case: forget.Case

    @property
    def fewest(self) -> int:
        return forget.fewest_memories(self.case) or 0

    @property
    def herbs(self) -> int:
        return len(self.case.herbs)

    @property
    def named(self) -> str | None:
        return self.case.named

    @property
    def binds(self) -> tuple[str, ...]:
        return self.case.binds

    def burn(self, light: str, wet: str | None, cut: str | None) -> Forgotten:
        """The forgetting done: its `outcome` id and the memories it costs. The minigame's refusal codes pass through as
        the engine's; a plan that does not forget is refused `unforgotten`, so it costs nothing."""
        try:
            result = forget.commit(self.case, forget.Plan(light, wet, cut))
        except forget.Refused as refused:
            raise Refused(refused.reason) from None
        if result.outcome is None:
            raise Refused("unforgotten")
        return Forgotten(result.outcome, len(result.burnt))


@dataclass(frozen=True)
class HearthSmoke:
    """A smoke as a daylight form: the forgetting's rules and solver, bound at the counter for the household to light, so
    nobody forgets anything and it costs no memory."""
    case: forget.Case

    @property
    def reaches(self) -> tuple[str, ...]:
        """A smoke works on a sickroom's air, never on a person, an animal or a thing."""
        return ()

    @property
    def guided(self) -> bool:
        return self.case.guide is not None

    @property
    def binds(self) -> tuple[str, ...]:
        return self.case.binds

    def seal(self, plan: tuple[str, ...], /) -> Called:
        """The bundle of `plan` (the herb to light, the herb to wet and the tie to cut, an empty string for none) bound: its
        `outcome` id and the herb-bed plants binding it uses up, or the minigame's refusals; a bundle that does not do it is
        `MISS`."""
        light, wet, cut = (plan + ("", "", ""))[:3]
        try:
            result = forget.commit(self.case, forget.Plan(light, wet or None, cut or None))
        except forget.Refused as refused:
            raise Refused(refused.reason) from None
        if result.outcome is None:
            raise Refused(MISS)
        return Called(result.outcome, self.case.binds)
