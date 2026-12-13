"""What the back room holds for tonight (docs/decisions/workings.md, "What the workings cost, and why each cost bites"):
every owed working and every slack ring the night's work lists (`night_renewals`) with why it would be refused, and whether any of it can be done tonight."""

from ..state import State
from ..world import World
from .call import call_work
from .forgetting import forget_work
from .night import night_work
from .release import release_work
from .renewal import night_renewals

SHORT = "not_enough_hours"
"""A working the night's hours do not cover: staying up buys the hours."""


def refusals(state: State, world: World) -> list[str | None]:
    """Why each owed working and each slack ring the night's work lists would be refused (None: it can be done now)."""
    return [w.refused for w in (*night_work(state, world), *release_work(state, world), *call_work(state, world),
                                *forget_work(state, world), *night_renewals(state, world))]


def doable_tonight(state: State, world: World) -> bool:
    """Some owed working or slack ring can be done tonight: now, or once staying up has bought the hours. A releasing is
    not counted: a stay-up rules it out (#974)."""
    return any(w.refused is None or w.refused == SHORT for w in (*night_work(state, world), *call_work(state, world),
                                                                *forget_work(state, world), *night_renewals(state, world)))
