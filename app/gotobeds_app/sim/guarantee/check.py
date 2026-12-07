"""The acceptance fork as an invariant: one `WORK_GUARANTEED` violation per commission a step accepts that its fork can't
finish by its due day."""

from gotobeds_app.content import Library
from gotobeds_app.engine import State, World

from ..violation import WORK_GUARANTEED, Violation
from .cause import cause
from .fork import fork_at, search

BUDGET = 100_000
"""States a fork's search may reach before it is called undecided, a failure; shipped content's largest passing search
reaches a few thousand."""


def check_accepted(before: State, after: State, library: Library, world: World) -> list[Violation]:
    if after.ending is not None:
        return []
    was = {o.visit for o in before.ledger if o.promised}
    found: list[Violation] = []
    for entry in (o for o in after.ledger if o.promised and o.visit not in was):
        searched = search(fork_at(after, entry.visit), library, world, entry, BUDGET)
        where = f"{entry.visit} taken day {after.day} {after.slot.value}, due {entry.due}"
        if searched.found is None:
            found.append(Violation(WORK_GUARANTEED, f"{where}: undecided after {searched.states} states"))
        elif not searched.found and not searched.froze:
            found.append(Violation(WORK_GUARANTEED, f"{where}: {cause(world, entry, searched.seen)}"))
    return found
