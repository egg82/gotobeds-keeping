"""The content's forgetting cases (`forgettings.json`, a list in the case format of `minigames.forget.case_from_data`),
their checks, each case as the engine's `Forgetting` (the only place the two meet) and as the page may see it
(`ForgetTable`).

`check_forgettings(content, forgettings)`: `case_fails` at `forgettings.<case id>` for a case `forget.check_case` does
not pass, detail its failure codes; then per visit reply naming `forgets`, `unknown_id` at
`visits[i].on_outcome.<k>.forgets` for a case not here and `owes_without_due` there when the visit has no
`due_in_days`."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, TypeGuard

from ..engine import Content, ContentFormatError, Forgotten, Refused
from ..minigames import forget
from .problem import Problem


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


@dataclass(frozen=True)
class ForgetHerb:
    id: str
    short: str
    memory: str | None
    kind: str
    """"reed", "myrtle" or "moss"."""
    catches_from: str | None
    passes_to: str | None
    rule: str


@dataclass(frozen=True)
class ForgetStep:
    act: str
    """"light" or "wet" (`herb`), "cut" (`tie`) or "commit" (light the bundle)."""
    herb: str | None
    tie: str | None
    lights: tuple[tuple[str, str], ...]
    """(kind, id) of the pieces the step is about: kind "herb" or "tie"."""
    do: str
    why: str


@dataclass(frozen=True)
class ForgetTable:
    """A forgetting case as the page may see it: the bundle, its goal and its guided First. The `outcome` ids are never
    copied here (an outcome id can name the answer); the page reads the fire live from the herbs' rules."""
    id: str
    herbs: tuple[ForgetHerb, ...]
    ties: tuple[tuple[str, str, str], ...]
    """(id, herb, herb) of each tie."""
    burn: tuple[str, ...]
    spare: tuple[str, ...]
    wish: str | None
    steps: tuple[ForgetStep, ...]
    walk: tuple[str, ...]


def _step(step: forget.Step) -> ForgetStep:
    lights = tuple((p.kind, p.id) for p in step.lights)
    match step.act:
        case forget.Light(herb=h):
            return ForgetStep("light", h, None, lights, step.do, step.why)
        case forget.Wet(herb=h):
            return ForgetStep("wet", h, None, lights, step.do, step.why)
        case forget.Cut(tie=t):
            return ForgetStep("cut", None, t, lights, step.do, step.why)
        case forget.Commit():
            return ForgetStep("commit", None, None, lights, step.do, step.why)


def forget_table_of(case: forget.Case) -> ForgetTable:
    guide = case.guide
    return ForgetTable(case.id, tuple(ForgetHerb(h.id, h.short, h.memory, h.kind, h.catches_from, h.passes_to, h.rule)
                                      for h in case.herbs),
                       tuple((t.id, *t.herbs) for t in case.ties), case.burn, case.spare, case.wish,
                       () if guide is None else tuple(_step(s) for s in guide.steps), () if guide is None else guide.walk)


def forget_tables_of(cases: Mapping[str, forget.Case]) -> Mapping[str, ForgetTable]:
    return MappingProxyType({i: forget_table_of(c) for i, c in cases.items()})
