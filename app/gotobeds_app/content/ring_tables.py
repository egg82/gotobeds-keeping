"""A ring threading case as the page may see it: its places, charms, subjects, goal and guided First. Which verdicts hold
and their `outcome` ids are never copied here (the outcome ids can name the answer); the page reads the ring live from
the charms' rules, as it is shown them."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ..minigames import ring


@dataclass(frozen=True)
class RingCharm:
    id: str
    name: str
    kind: str
    """"name", "hold", "free", "root" or "lead"."""
    names: str | None
    """For a `name` charm, the subject id it names; None otherwise."""
    asks: bool
    rule: str


@dataclass(frozen=True)
class RingStep:
    act: str
    """"place" (thread `charm` at place `at`) or "commit" (tie off)."""
    charm: str | None
    at: int | None
    lights: tuple[tuple[str, str], ...]
    """(kind, id) of the pieces the step is about: kind "charm" or "subject"."""
    do: str
    why: str


@dataclass(frozen=True)
class RingTable:
    id: str
    places: int
    charms: tuple[RingCharm, ...]
    subjects: tuple[tuple[str, str], ...]
    """(id, name) of each subject a charm can name."""
    goal: str
    steps: tuple[RingStep, ...]
    """The guided First's steps in order; empty for a case with no guide."""
    walk: tuple[str, ...]


def _step(step: ring.Step) -> RingStep:
    lights = tuple((p.kind, p.id) for p in step.lights)
    if isinstance(step.act, ring.Place):
        return RingStep("place", step.act.charm, step.act.at, lights, step.do, step.why)
    return RingStep("commit", None, None, lights, step.do, step.why)


def ring_table_of(case: ring.Case) -> RingTable:
    guide = case.guide
    return RingTable(case.id, case.places, tuple(RingCharm(c.id, c.name, c.kind, c.names, c.asks, c.rule) for c in case.charms),
                     tuple((s.id, s.name) for s in case.subjects), case.goal,
                     () if guide is None else tuple(_step(s) for s in guide.steps), () if guide is None else guide.walk)


def ring_tables_of(threadings: Mapping[str, ring.Case]) -> Mapping[str, RingTable]:
    return MappingProxyType({id: ring_table_of(case) for id, case in threadings.items()})
