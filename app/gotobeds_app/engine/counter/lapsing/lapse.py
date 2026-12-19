"""A commission settling as a missed date does (docs/decisions/days.md, "Every played day is worth playing"): it leaves the
ledger recording `"none"`, and work promised on it is a promise broken to its patron. Entering a day lapses every commission
due before it (`visits.expire`); `LetItGo` lapses one now (`let_it_go.py`)."""

from ...standing.patrons import broken
from ...state import Open, State, replace
from ...world import World
from .pool_echo import note_let_down
from .stays_away import note_break


def lapse(state: State, world: World, gone: tuple[Open, ...], result: str = "none") -> State:
    """`state` with each of `gone`, in order, off the ledger recording `result` (`"none"`, or `"let_go"` for an ordinary
    customer's promise let go by choice); each one owed work is a promise broken, and an ordinary customer's goes on
    `State.let_down` from its due day (`counter/lapsing/pool_echo.py`)."""
    after = replace(state, ledger=tuple(o for o in state.ledger if o not in gone),
                    results=(*state.results, *((o.visit, result) for o in gone)))
    for o in gone:
        if o.promised:
            after = note_let_down(after, world, o.visit, result, o.due)
    for o in gone:
        visit = next((v for v in world.content.visits if v.id == o.visit), None)
        if o.promised and visit is not None:
            after = note_break(broken(after, world, visit), world, visit, o)
    return after
