"""The states the search never expands: those that provably cannot finish the owed remedy. Sound, so it never cuts a
state a finish exists from; the exact slot-aware reading (`finish_refusal`) is not used because its exactness is argued,
not proven."""

from gotobeds_app.engine import Open, State, World
from gotobeds_app.engine.marsh.assessor import book_back, by_heart
from gotobeds_app.engine.slots import counter_room


def _only_made(world: World, remedy: str) -> bool:
    """`remedy` reaches the shop only through `Make`: no trade offers it and no sourcing brings it."""
    return not any(x == remedy for s in world.content.sourcing for x, _ in s.brings) and not any(
        remedy in v.offers for v in world.content.visits if v.kind == "trade")


def hopeless(state: State, world: World, entry: Open) -> bool:
    """`entry`'s owed remedy is not held, no recipe that makes it is known by heart, and no day from `state.day` through
    `entry.due` has both counter time left and the book home, so no `Make` of it can ever be accepted (`make.py`)."""
    now = next((o for o in state.ledger if o.visit == entry.visit), None)
    if now is None or now.set_aside or now.owes is None or now.at_night or state.held(now.owes) > 0 or not _only_made(world, now.owes):
        return False
    recipes = [r for r in world.content.recipes if r.makes == now.owes]
    if not recipes or any(by_heart(state, r) for r in recipes):
        return False
    return not any(book_back(state, world, d) is None for d, _ in counter_room(state, world, now.due))
