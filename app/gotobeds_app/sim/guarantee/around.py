"""Whether a lot the engine refuses `held_for_promise` has a way around the choice: some one of its held payments can be
spent and every promise it was held for still has what it needs by its due day. An owed remedy is read by the engine's own
`finish_refusal` (a bed herb, other stock, another lot or a remake in time, each in the counter slots through the due day);
a forgetting's plant is back when the shop still holds the bundle's count, or the herb bed brings what it lacks in slots
with hours left through the due day, once in each week not yet tended, what it has grown (`engine/supply/bed.py`)."""

from gotobeds_app.engine import Open, Source, State, World, apply
from gotobeds_app.engine.slots import counter_slots
from gotobeds_app.engine.supply.bed import grown, tended
from gotobeds_app.engine.supply.comes import comes_in
from gotobeds_app.engine.supply.finish import finish_refusal
from gotobeds_app.engine.supply.needs import held_for


def _restored(state: State, world: World, promise: Open, item: str) -> bool:
    if promise.owes is not None:
        return finish_refusal(state, world, promise.due, promise.owes) is None
    short = world.forgettings[promise.forgets or ""].binds.count(item) - state.held(item)
    tendings, came = list(state.bought), 0
    for day, slot, hours in counter_slots(state, world, promise.due):
        for s in world.content.sourcing:
            if s.supply.kind == "herb_bed" and comes_in(world, s, day, slot) and hours >= s.hours and not tended(world, s, tendings, day):
                came += dict(grown(world, s, tendings, day)).get(item, 0)
                tendings.append((s.id, day))
    return came >= short


def goes_around(state: State, world: World, lot: str) -> bool:
    """Some held payment of `lot` can be spent with every promise it was held for restored in time."""
    sourcing = next(s for s in world.content.sourcing if s.id == lot)
    for item in sourcing.wants:
        promises = held_for(state, world, item)
        if state.held(item) > 0 and promises:
            after = apply(state, Source(lot, item), world)
            if all(_restored(after, world, p, item) for p in promises):
                return True
    return False
