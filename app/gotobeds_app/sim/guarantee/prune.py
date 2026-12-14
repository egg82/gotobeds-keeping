"""The states the search never expands: those that provably cannot finish the owed remedy. Sound, so it never cuts a
state a finish exists from; the exact slot-aware reading (`finish_refusal`) is not used because its exactness is argued,
not proven."""

from gotobeds_app.engine import Open, State, World, counted
from gotobeds_app.engine.marsh.assessor import book_back, by_heart
from gotobeds_app.engine.slots import counter_room
from gotobeds_app.engine.supply.cap import past_cap

from ..deadlines import work_needs
from .cause import uses


def _only_made(world: World, remedy: str) -> bool:
    """`remedy` reaches the shop only through `Make`: no trade offers it and no sourcing brings it."""
    return not any(x == remedy for s in world.content.sourcing for x, _ in s.brings) and not any(
        remedy in v.offers for v in world.content.visits if v.kind == "trade")


def _past_cap(state: State, world: World, now: Open) -> bool:
    """The work binds more of a thing than the shop holds and than a cap lets it ever hold (`cap.past_cap`); a recipe's
    inputs count only while its remedy must still be made."""
    made = now.owes is not None and (state.held(now.owes) > 0 or not _only_made(world, now.owes))
    binds = counted(work_needs(world, now)) if made else uses(world, now)
    return any(state.held(x) < n for x, n, _ in past_cap(world.content, binds))


def hopeless(state: State, world: World, entry: Open) -> bool:
    """`entry`'s work binds more of a thing than the shop can come to hold (`_past_cap`), or its owed remedy is not held,
    no recipe that makes it is known by heart, and no day from `state.day` through `entry.due` has both counter time left
    and the book home, so no `Make` of it can ever be accepted (`make.py`)."""
    now = next((o for o in state.ledger if o.visit == entry.visit), None)
    if now is not None and not now.set_aside and _past_cap(state, world, now):
        return True
    if now is None or now.set_aside or now.owes is None or now.at_night or state.held(now.owes) > 0 or not _only_made(world, now.owes):
        return False
    recipes = [r for r in world.content.recipes if r.makes == now.owes]
    if not recipes or any(by_heart(state, r) for r in recipes):
        return False
    return not any(book_back(state, world, d) is None for d, _ in counter_room(state, world, now.due))
