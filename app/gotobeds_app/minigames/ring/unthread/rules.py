"""The releasing rules: take charms off a keeping one at a time, read the cord live, then unthread it for real. Pure
functions over frozen values.

The reading is the ring threading's (`..rules.read_cord`), over the cord as it stands: take a charm off and the cord
closes up, so the two either side now sit together and act on each other. Each subject's fate is settled the first
time, after a charm comes off, that the cord no longer holds it: `freed` when the reading frees it (a free reaches it
and no root does), else `lost`. Either is for good, whatever comes off after. The releasing is

- `released` when every subject in `frees` is freed and every other subject is still held;
- `spoiled` when any subject's fate goes otherwise (one to free is lost, or one to keep goes);
- `open` otherwise.

Only the charms in play (`Case.standing`) act. An inert charm stays on the cord and keeps its neighbours apart, as an
empty place does in a threading, and a subject only inert charms name stays held, out of this releasing's reach. A charm
gone earlier is off the cord. Places keep the numbers they had on the whole cord, so a reading names the same place
however many charms are off.
"""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Literal

from ..rules import Act, Refused, SubjectReading, read_cord
from ..model import Charm
from .model import Case, Plan

Fate = Literal["freed", "lost"]
Status = Literal["open", "released", "spoiled"]


@dataclass(frozen=True)
class Reading:
    """The cord as pencilled. `left` is the places still on it, in cord order; `quiet` the places silenced by a lead;
    `acts` every act on the closed-up cord, by place; `subjects` each subject's live reading; `fates` each settled
    subject's fate (a subject still held is absent); `status` as the module docstring says."""
    left: tuple[int, ...]
    quiet: tuple[int, ...]
    acts: tuple[Act, ...]
    subjects: Mapping[str, SubjectReading]
    fates: Mapping[str, Fate]
    status: Status


@dataclass(frozen=True)
class Outcome:
    """What unthreading did. `released`: `outcome` is the case's authored id and `partial` whether the keeping still
    holds someone. `unreleased`: the plan does not release, nothing is done (`outcome` None) and the player tries again
    for nothing."""
    kind: Literal["released", "unreleased"]
    outcome: str | None
    partial: bool


def start(case: Case) -> Plan:
    """Nothing pencilled off: the keeping as it hangs."""
    return Plan(())


HELD = SubjectReading("held", False, False)


def _cord(case: Case, left: tuple[int, ...], charm: Callable[[str], Charm], live: frozenset[str], read: tuple[str, ...]
          ) -> tuple[tuple[int, ...], tuple[Act, ...], Mapping[str, SubjectReading]]:
    """The reading of the places `left`, closed up, with places numbered as on the whole cord: an inert charm reads as
    an empty place, and the subjects not in `read` as held."""
    ring = tuple(case.charms[i].id if case.charms[i].id in live else None for i in left)
    quiet, acts, subjects = read_cord(charm, read, ring)
    return (tuple(left[i] for i in quiet), tuple(Act(left[a.by], left[a.on], a.subject, a.kind) for a in acts),
            {s.id: subjects.get(s.id, HELD) for s in case.subjects})


def _settle(fates: dict[str, Fate], subjects: Mapping[str, SubjectReading]) -> None:
    for s, r in subjects.items():
        if s not in fates and r.state != "held":
            fates[s] = "freed" if r.state == "freed" else "lost"


def _status(case: Case, fates: Mapping[str, Fate]) -> Status:
    if any(fates.get(s) == "lost" for s in case.frees) or any(s.id not in case.frees and s.id in fates for s in case.subjects):
        return "spoiled"
    return "released" if all(fates.get(s) == "freed" for s in case.frees) else "open"


@dataclass(frozen=True)
class Pencilled:
    """A plan's `reading` carried forward one charm at a time (`pencil`, `pencil_off`), so a solver walking every plan
    reads each step once rather than each plan from the start. `charm`, `live` and `read` are fixed for the case."""
    taken: tuple[str, ...]
    reading: Reading
    charm: Callable[[str], Charm]
    live: frozenset[str]
    read: tuple[str, ...]


def pencil(case: Case) -> Pencilled:
    """Nothing pencilled off yet: the case's `settled` subjects start freed, and every other fate is settled as the
    keeping hangs."""
    left = tuple(i for i, c in enumerate(case.charms) if case.standing(c.id) != "gone")
    by_id = {c.id: c for c in case.charms}.__getitem__  # read_cord looks charms up thousands of times in a solve
    live = frozenset(case.live)
    named = [(case.charms[i].id in live, case.charms[i].names) for i in left if case.charms[i].names is not None]
    out = {s for on, s in named if not on} - {s for on, s in named if on}
    read = tuple(s.id for s in case.subjects if s.id not in out)
    fates: dict[str, Fate] = {s: "freed" for s in case.settled}
    quiet, acts, subjects = _cord(case, left, by_id, live, read)
    _settle(fates, subjects)
    return Pencilled((), Reading(left, quiet, acts, subjects, fates, _status(case, fates)), by_id, live, read)


def pencil_off(case: Case, at: Pencilled, charm: str) -> Pencilled:
    """`at` with `charm` off too and the fates it settles, unchecked (`take` says which charms may come off)."""
    left = tuple(i for i in at.reading.left if case.charms[i].id != charm)
    quiet, acts, subjects = _cord(case, left, at.charm, at.live, at.read)
    fates = dict(at.reading.fates)
    _settle(fates, subjects)
    return replace(at, taken=(*at.taken, charm), reading=Reading(left, quiet, acts, subjects, fates, _status(case, fates)))


def reading(case: Case, plan: Plan) -> Reading:
    """The reading of `plan` (module docstring): the case's `settled` subjects start freed, and every other fate is
    settled at the start and after each charm comes off, in the order taken."""
    at = pencil(case)
    for charm in plan.taken:
        at = pencil_off(case, at, charm)
    return at.reading


def take(case: Case, plan: Plan, charm: str) -> Plan:
    """`plan` with `charm` pencilled off too. Refused: `unknown_charm`, `charm_gone` (already off, tonight or by an
    earlier releasing), `charm_inert` (not in play: another visit's), `settled` (the reading is no longer open: released
    or spoiled), `out_of_hours` (`case.hours` charms are already off)."""
    if charm not in {c.id for c in case.charms}:
        raise Refused("unknown_charm")
    standing = case.standing(charm)
    if charm in plan.taken or standing == "gone":
        raise Refused("charm_gone")
    if standing == "inert":
        raise Refused("charm_inert")
    if reading(case, plan).status != "open":
        raise Refused("settled")
    if len(plan.taken) >= case.hours:
        raise Refused("out_of_hours")
    return Plan((*plan.taken, charm))


def undo(case: Case, plan: Plan) -> Plan:
    """`plan` with the last charm pencilled off put back. Refused: `nothing_taken`."""
    if not plan.taken:
        raise Refused("nothing_taken")
    return Plan(plan.taken[:-1])


def commit(case: Case, plan: Plan) -> Outcome:
    """Unthread it for real: `released` when the plan's reading is, else `unreleased` (nothing done, nothing paid). A
    plan the rules would not have built (a charm off twice, or past the hours) is refused with `take`'s code."""
    built = start(case)
    for charm in plan.taken:
        built = take(case, built, charm)
    if reading(case, built).status == "released":
        return Outcome("released", case.outcome, case.partial)
    return Outcome("unreleased", None, False)
