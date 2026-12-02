"""The content's forgetting cases (`data/workings/forgettings.json`, a list in the case format of `minigames.forget.case_from_data`),
their checks, and each case as the engine's `Forgetting`: the only place the two meet.

`check_forgettings(content, forgettings)`: `case_fails` at `forgettings.<case id>` for a case `forget.check_case` does
not pass, detail its failure codes; `thread_crosses_card` at the same path for a case whose thread runs through a
card it does not tie or whose knot lands on one, at the phone's width or the desktop's, detail each as
`<width>:<tie id>:<herb id>`; then per visit reply naming `forgets`, `unknown_id` at
`visits[i].on_outcome.<k>.forgets` for a case not here and `owes_without_due` there when the visit has no
`due_in_days`."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, TypeGuard

from ...engine import Content, ContentFormatError, Forgotten, Refused
from ...minigames import forget
from ..problem import Problem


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


def _problems(content: Content, forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    for case_id, case in forgettings.items():
        if not (verdict := forget.check_case(case)).ok:
            yield Problem(f"forgettings.{case_id}", "case_fails", verdict.failures)
        if found := forget.layout.crossings({h.id: h.at for h in case.herbs}, [(t.id, *t.herbs) for t in case.ties]):
            yield Problem(f"forgettings.{case_id}", "thread_crosses_card", tuple(found))
    for i, v in enumerate(content.visits):
        for k, reply in v.on_outcome.items():
            if reply.forgets is None:
                continue
            where = f"visits[{i}].on_outcome.{k}.forgets"
            if reply.forgets not in forgettings:
                yield Problem(where, "unknown_id")
            if v.due_in_days is None:
                yield Problem(where, "owes_without_due")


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
