"""A ring threading or releasing case as the page may see it: its charms, subjects, goal and guided First. Which
verdicts hold and the `outcome` ids are never copied here (an outcome id can name the answer); the page reads the ring
live from the charms' rules, as it is shown them."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ..minigames import ring
from ..minigames.ring import unthread
from .unthreadings import Unthreading, hanging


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
    """"place" (thread `charm` at place `at`), "take" (take `charm` off) or "commit" (tie off, or unthread)."""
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
    holds: tuple[str, ...]
    """The verdicts the goal can read for the ring to hold (a tie-off on any other is refused at no cost); never what
    each leads to."""
    steps: tuple[RingStep, ...]
    """The guided First's steps in order; empty for a case with no guide."""
    done: str
    everyday: bool = False
    """A daylight knot, tied at the counter (docs/decisions/workings.md, "Every working has an everyday form at the
    counter")."""
    thread: str | None = None
    """The colour a knot's thread is drawn in, `#rrggbb`, where the case has its own."""
    side: str | None = None
    """The subject the ring may hold too, winning with the side effect; never which outcome that leads to."""
    goal_line: str | None = None
    """The case's authored goal line, shown instead of the one the page builds; None for most cases."""


def _step(step: ring.Step) -> RingStep:
    lights = tuple((p.kind, p.id) for p in step.lights)
    if isinstance(step.act, ring.Place):
        return RingStep("place", step.act.charm, step.act.at, lights, step.do, step.why)
    return RingStep("commit", None, None, lights, step.do, step.why)


def ring_table_of(case: ring.Case, everyday: bool = False) -> RingTable:
    guide = case.guide if case.guide is not None else ring.walk(case)
    return RingTable(case.id, case.places, tuple(RingCharm(c.id, c.name, c.kind, c.names, c.asks, c.rule) for c in case.charms),
                     tuple((s.id, s.name) for s in case.subjects), case.goal,
                     tuple(case.holds),
                     () if guide is None else tuple(_step(s) for s in guide.steps), "" if guide is None else guide.done, everyday, case.thread,
                     None if case.side is None else case.side.subject, case.goal_line)


def ring_tables_of(threadings: Mapping[str, ring.Case], knots: frozenset[str] = frozenset()) -> Mapping[str, RingTable]:
    """Each case's table, those in `knots` marked `everyday`."""
    return MappingProxyType({id: ring_table_of(case, id in knots) for id, case in threadings.items()})


@dataclass(frozen=True)
class UnthreadTable:
    id: str
    charms: tuple[RingCharm, ...]
    """Round the cord in order, clockwise from the top: the whole cord, gone charms included."""
    gone: tuple[str, ...]
    """The charms off the cord as it hangs: taken off by an earlier releasing, or their subject freed by one."""
    inert: tuple[str, ...]
    """The charms another visit's: on the cord, drawn dimmed, they can't come off and do nothing."""
    subjects: tuple[tuple[str, str], ...]
    frees: tuple[str, ...]
    """The subjects to free; every other subject must stay held."""
    settled: tuple[str, ...]
    """Those of `frees` an earlier releasing already freed."""
    hours: int
    """The most charms that can come off."""
    steps: tuple[RingStep, ...]
    """The guided First's steps in order, act "take" (`charm`) or "commit"; empty for a case with no guide."""
    done: str


def _take_step(step: unthread.Step) -> RingStep:
    lights = tuple((p.kind, p.id) for p in step.lights)
    if isinstance(step.act, unthread.Take):
        return RingStep("take", step.act.charm, None, lights, step.do, step.why)
    return RingStep("commit", None, None, lights, step.do, step.why)


def unthread_table_of(case: unthread.Case) -> UnthreadTable:
    guide = case.guide
    by = case.standings
    return UnthreadTable(case.id, tuple(RingCharm(c.id, c.name, c.kind, c.names, c.asks, c.rule) for c in case.charms),
                         tuple(c for c, s in by.items() if s == "gone"), tuple(c for c, s in by.items() if s == "inert"),
                         tuple((s.id, s.name) for s in case.subjects), case.frees, case.settled, case.hours,
                         () if guide is None else tuple(_take_step(s) for s in guide.steps), "" if guide is None else guide.done)


def unthread_table_hanging(u: Unthreading, off: tuple[str, ...], settled: tuple[str, ...]) -> UnthreadTable:
    """`u`'s table on its ring as it hangs now (`unthreadings.hanging`)."""
    return unthread_table_of(hanging(u.case, off, settled))
