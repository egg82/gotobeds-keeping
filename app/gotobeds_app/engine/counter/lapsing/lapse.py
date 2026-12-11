"""A commission settling as a missed date does (docs/decisions/days.md, "Every played day is worth playing"): it leaves the
ledger recording `"none"`, and work promised on it is a promise broken to its patron. Entering a day lapses every commission
due before it (`visits.expire`); `LetItGo` lapses one now (`let_it_go.py`)."""

from ...standing.patrons import broken
from ...state import Open, State, replace
from ...world import World


def lapse(state: State, world: World, gone: tuple[Open, ...]) -> State:
    """`state` with each of `gone`, in order, off the ledger recording `"none"`; each one owed work is a promise broken."""
    after = replace(state, ledger=tuple(o for o in state.ledger if o not in gone),
                    results=(*state.results, *((o.visit, "none") for o in gone)))
    for o in gone:
        visit = next((v for v in world.content.visits if v.id == o.visit), None)
        if o.promised and visit is not None:
            after = broken(after, world, visit)
    return after
