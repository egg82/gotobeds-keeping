"""Which of the answers a visit offers, and which of the clues a shelf holds, the policies' runs took: a readout, never a
failure. An answer is a diagnosis visit's remedy (by its outcome) or an ask visit's pick; a visit counts as offered once a
run had it at the counter."""

from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Daylight, Serve, World

from ..players.picks import take
from ..run import Run

type Answer = tuple[str, str]
"""(visit id, outcome)."""


@dataclass(frozen=True)
class Taken:
    came: frozenset[str] = frozenset()
    """The visits that reached the counter."""
    picked: frozenset[Answer] = frozenset()
    clues: frozenset[str] = frozenset()
    """The shelves whose clue was seen."""
    said: frozenset[str] = frozenset()
    """The news lines said."""

    def __or__(self, other: "Taken") -> "Taken":
        return Taken(self.came | other.came, self.picked | other.picked, self.clues | other.clues, self.said | other.said)


def offered(library: Library, world: World, visit_id: str) -> tuple[str, ...]:
    """The outcomes `visit_id` offers: its case's remedies for a diagnosis, its picks for an ask, none for another kind."""
    visit = world.content.visit_by_id[visit_id]
    if visit.kind == "diagnosis" and visit.case in library.cases:
        return tuple(dict.fromkeys(r.outcome for r in library.cases[visit.case or ""].remedies))
    return tuple(p.outcome for p in visit.picks) if visit.kind == "ask" else ()


def taken(library: Library, world: World, run: Run) -> Taken:
    """What `run` reached, answered and found."""
    picked: set[Answer] = set()
    for command in run.log:
        visit = world.content.visit_by_id.get(getattr(command, "visit", ""))
        if visit is None:
            continue
        if isinstance(command, Serve) and visit.case in library.cases:
            picked.add((visit.id, library.cases[visit.case or ""].remedy(command.remedy).outcome))
        elif isinstance(command, Choose | Daylight):
            picked |= {(visit.id, p.outcome) for p in visit.picks if take(library, visit, p.outcome) == command}
    return Taken(frozenset(run.readout.first_came), frozenset(picked), frozenset(shelf for shelf, _ in run.state.clues),
                 frozenset(line for _, line, _ in run.state.said))


def unpicked(library: Library, world: World, found: Taken) -> list[Answer]:
    """Each answer of a visit some run had at the counter that no run took, in content order."""
    return [(v.id, o) for v in world.content.visits if v.id in found.came for o in offered(library, world, v.id)
            if (v.id, o) not in found.picked]


def unfound(world: World, found: Taken) -> list[str]:
    """Each shelf that holds a clue and whose clue no run saw."""
    return [s.id for s in world.content.shelves if s.clue and s.id not in found.clues]
