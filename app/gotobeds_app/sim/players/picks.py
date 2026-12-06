"""An ask visit's picks as the commands that take them."""

from gotobeds_app.engine import Choose, State, World, counter


def picks(state: State, world: World) -> list[Choose]:
    """A `Choose` per pick of the ask visit at the counter; empty when none is there."""
    visit = world.content.visit_by_id.get(counter(state, world) or "")
    if visit is None or visit.kind != "ask" or any(o.visit == visit.id for o in state.ledger):
        return []
    return [Choose(visit.id, p.outcome) for p in visit.picks]
