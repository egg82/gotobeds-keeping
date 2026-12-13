"""The ring rules: thread charms into places, read the ring live, then tie it off. Pure functions over frozen values.

The reading, the same for every keeping (the same charm always does the same thing):
- A charm's neighbours are the occupied places directly either side of it round the cord (one when only two places
  exist; an empty place between two charms keeps them apart). On an open thread (`Case.open`, every daylight knot) the
  cord does not close: the first and last places are not neighbours, so a place at an end has one neighbour.
- A non-lead charm beside a lead is quiet and does nothing. Every other placed charm is live.
- A live `hold`, `free` or `root` acts on the subject each live `name` beside it names.
- A subject is freed when a free reaches it and no root does; otherwise held when a hold reaches it; otherwise unheld.
  It is held asked when every hold on it runs through a namer that asks.
- A ring that holds the goal and also holds the case's side subject (`Case.side`) wins with the side effect: its
  outcome is the side's (`with_side`). Otherwise a ring that roots the goal records the case's rooted outcome for its
  verdict where it has one (`Case.rooted`), and the loose one in `holds` where it does not root it.
"""
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Literal

from .model import ACTORS, Case, Charm, Plan, Verdict

Kind = Literal["held", "slack"]
State = Literal["held", "freed", "unheld"]


class Refused(Exception):
    """A step the rules refuse; `reason` is a code: `unknown_charm`, `bad_place`, `place_taken`, `charm_used`,
    `place_empty` or `incomplete_plan`. A refused step changes nothing."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Act:
    """The live charm at place `by` acting (`kind`: hold, free or root) on `subject`, named by the charm at `on`."""
    by: int
    on: int
    subject: str
    kind: str


@dataclass(frozen=True)
class SubjectReading:
    state: State
    asked: bool
    """Held, and every hold on it runs through a namer that asks."""
    rooted: bool


@dataclass(frozen=True)
class Reading:
    """The live ring. `quiet` is the places silenced by a lead, in place order; `acts` every act, by acting place then
    neighbour order; `subjects` every subject of the case; `verdict` the goal's: `freed`, `unheld`, `asked` or
    `fast` (held, not all of it the subject's to undo)."""
    quiet: tuple[int, ...]
    acts: tuple[Act, ...]
    subjects: Mapping[str, SubjectReading]
    verdict: Verdict


@dataclass(frozen=True)
class Outcome:
    """What tying the ring off did. `held`: the goal's verdict is one of the case's `holds`; `outcome` is its authored
    id (the field a commission reads). `slack`: the ring does not hold, nothing is tied (`outcome` None) and the
    player retries free. `verdict` is the goal's reading either way; `side` that a held ring holds the case's side
    subject too, so `outcome` is the side's."""
    kind: Kind
    verdict: Verdict
    outcome: str | None
    side: bool = False


def start(case: Case) -> Plan:
    """An empty plan: every place of `case` empty."""
    return Plan((None,) * case.places)


def neighbours(ring: tuple[str | None, ...], i: int, closed: bool = True) -> tuple[int, ...]:
    """The occupied places either side of place `i` (none if `i` is empty); `closed` false is an open thread, whose
    ends have no neighbour beyond them."""
    n = len(ring)
    if ring[i] is None:
        return ()
    out: list[int] = []
    for j in ((i - 1) % n, (i + 1) % n) if closed else (i - 1, i + 1):
        if 0 <= j < n and j != i and ring[j] is not None and j not in out:
            out.append(j)
    return tuple(out)


type CharmOf = Callable[[str], Charm]


def _quiet(charm: CharmOf, ring: tuple[str | None, ...], closed: bool) -> tuple[bool, ...]:
    def kind(i: int) -> str:
        c = ring[i]
        return "" if c is None else charm(c).kind
    return tuple(c is not None and kind(i) != "lead" and any(kind(j) == "lead" for j in neighbours(ring, i, closed))
                 for i, c in enumerate(ring))


def _acts(charm: CharmOf, ring: tuple[str | None, ...], quiet: tuple[bool, ...], closed: bool) -> tuple[Act, ...]:
    out: list[Act] = []
    for i, c in enumerate(ring):
        if c is None or quiet[i] or charm(c).kind not in ACTORS:
            continue
        for j in neighbours(ring, i, closed):
            namer = charm(ring[j] or "")
            if not quiet[j] and namer.kind == "name" and namer.names is not None:
                out.append(Act(i, j, namer.names, charm(c).kind))
    return tuple(out)


def _subject(charm: CharmOf, ring: tuple[str | None, ...], acts: tuple[Act, ...], subject: str) -> SubjectReading:
    on = [a for a in acts if a.subject == subject]
    holds = [a for a in on if a.kind == "hold"]
    rooted = any(a.kind == "root" for a in on)
    state: State = "freed" if any(a.kind == "free" for a in on) and not rooted else "held" if holds else "unheld"
    asked = state == "held" and all(charm(ring[a.on] or "").asks for a in holds)
    return SubjectReading(state, asked, rooted)


def read_cord(charm: CharmOf, subjects: Iterable[str], ring: tuple[str | None, ...], closed: bool = True
              ) -> tuple[tuple[int, ...], tuple[Act, ...], Mapping[str, SubjectReading]]:
    """The reading of any cord (module docstring): the quiet places, every act and each of `subjects`' reading. `charm`
    looks a charm up by id; `closed` false reads an open thread. Threading reads its plan with it, and unthreading the cord left once charms come off."""
    quiet = _quiet(charm, ring, closed)
    acts = _acts(charm, ring, quiet, closed)
    return (tuple(i for i, q in enumerate(quiet) if q), acts,
            {s: _subject(charm, ring, acts, s) for s in subjects})


def _verdict(r: SubjectReading) -> Verdict:
    if r.state == "freed":
        return "freed"
    if r.state == "unheld":
        return "unheld"
    return "asked" if r.asked else "fast"


def reading(case: Case, plan: Plan) -> Reading:
    """The live reading of `plan`'s ring, full or not (module docstring)."""
    quiet, acts, subjects = read_cord(case.charm, (s.id for s in case.subjects), plan.ring, not case.open)
    return Reading(quiet, acts, subjects, _verdict(subjects[case.goal]))


def with_side(case: Case, read: Reading) -> bool:
    """The ring as read holds the case's side subject: tied off holding its goal, it wins with the side effect."""
    return case.side is not None and read.subjects[case.side.subject].state == "held"


def place(case: Case, plan: Plan, charm: str, at: int) -> Plan:
    """`plan` with `charm` threaded at place `at`. Refused: `unknown_charm`, `bad_place`, `place_taken` (lift it
    first), `charm_used` (it is already threaded elsewhere)."""
    if charm not in {c.id for c in case.charms}:
        raise Refused("unknown_charm")
    if not 0 <= at < case.places:
        raise Refused("bad_place")
    if plan.ring[at] is not None:
        raise Refused("place_taken")
    if charm in plan.ring:
        raise Refused("charm_used")
    return Plan(plan.ring[:at] + (charm,) + plan.ring[at + 1:])


def lift(case: Case, plan: Plan, at: int) -> Plan:
    """`plan` with the charm at place `at` taken back off. Refused: `bad_place`, `place_empty`."""
    if not 0 <= at < case.places:
        raise Refused("bad_place")
    if plan.ring[at] is None:
        raise Refused("place_empty")
    return Plan(plan.ring[:at] + (None,) + plan.ring[at + 1:])


def commit(case: Case, plan: Plan) -> Outcome:
    """Tie the ring off. Refused: `incomplete_plan` while any place is empty. `held` when the goal's verdict is in
    `case.holds`, with the side's outcome when the ring holds the side subject too (`with_side`), else the rooted
    outcome when the ring roots the goal and the case splits that verdict (`Case.rooted`); `slack` otherwise (nothing
    paid)."""
    if None in plan.ring:
        raise Refused("incomplete_plan")
    read = reading(case, plan)
    verdict = read.verdict
    if verdict not in case.holds:
        return Outcome("slack", verdict, None)
    if case.side is not None and with_side(case, read):
        return Outcome("held", verdict, case.side.holds[verdict], True)
    if verdict in case.rooted and read.subjects[case.goal].rooted:
        return Outcome("held", verdict, case.rooted[verdict])
    return Outcome("held", verdict, case.holds[verdict])
