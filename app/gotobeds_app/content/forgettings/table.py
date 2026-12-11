"""A forgetting case as the page may see it: the bundle, its goal and its guided First. The `outcome` ids are never
copied here (an outcome id can name the answer); the page reads the fire live from the herbs' rules."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ...minigames import forget


@dataclass(frozen=True)
class ForgetHerb:
    id: str
    short: str
    memory: str | None
    effect: str | None
    icon: str | None
    kind: str
    """"reed", "myrtle" or "moss"."""
    catches_from: str | None
    passes_to: str | None
    rule: str
    x: float
    """Where its card sits: a percentage of the bundle's width across,"""
    y: float
    """and em down from the bundle's top."""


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
    id: str
    smoke: bool
    """A smoke, burnt at the counter for its effects, not a forgetting that costs memories."""
    herbs: tuple[ForgetHerb, ...]
    ties: tuple[tuple[str, str, str], ...]
    """(id, herb, herb) of each tie."""
    burn: tuple[str, ...]
    spare: tuple[str, ...]
    wish: str | None
    steps: tuple[ForgetStep, ...]
    done: str
    height: float
    """The bundle's height in em."""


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
    guide = case.guide if case.guide is not None else forget.walk(case)
    return ForgetTable(case.id, case.smoke, tuple(ForgetHerb(h.id, h.short, h.memory, h.effect, h.icon, h.kind, h.catches_from, h.passes_to, h.rule, *h.at)
                                      for h in case.herbs),
                       tuple((t.id, *t.herbs) for t in case.ties), case.burn, case.spare, case.wish,
                       () if guide is None else tuple(_step(s) for s in guide.steps), "" if guide is None else guide.done, case.height)


def forget_tables_of(cases: Mapping[str, forget.Case]) -> Mapping[str, ForgetTable]:
    return MappingProxyType({i: forget_table_of(c) for i, c in cases.items()})
