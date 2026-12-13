"""What a visit's conclusion does to the state, and the hand-over that concludes an owed commission (`counter/visits.py`,
`counter/hand_over.py`)."""

from ..back_room.wall import choose_lapse, let_go
from ..content import Reply, Scene, Visit
from ..state import Open, State, replace
from ..stock import put, take
from ..world import World
from .patrons import kept
from .you import earn_name


def visit_of(world: World, beat: str) -> Visit | None:
    """The visit with id `beat`; None for a scene."""
    return next((v for v in world.content.visits if v.id == beat), None)


def concluded(state: State, world: World, visit: Visit, reply: Reply) -> State:
    """`state` once `visit` concludes with `reply`: the patron's trust moved by what it met, the name earned by a
    remedy of the player's own recipe, what the villager `pays` put in stock, the villager letting go of the keeping `reply.lets_go`
    names, and the ring `reply.lapses` names chosen to give way (`back_room/wall.py`)."""
    after = choose_lapse(put(earn_name(kept(state, world, visit, reply), world, reply), reply.pays), reply.lapses)
    return after if reply.lets_go is None else let_go(after, reply.lets_go, visit.villager)


def give(state: State, world: World, entry: Open) -> State:
    """`state` with the owed commission `entry` concluded by its hand-over: off the ledger, its `outcome` the result,
    and what that outcome meets paid (`concluded`). Stock is the caller's."""
    after = replace(state, results=(*state.results, (entry.visit, entry.outcome or "")),
                    ledger=tuple(o for o in state.ledger if o is not entry))
    visit = visit_of(world, entry.visit)
    return after if visit is None else concluded(after, world, visit, visit.on_outcome[entry.outcome or ""])


def collect(state: State, world: World, scene: Scene) -> State:
    """`state` with the unit of what `scene` `collects` handed over to its cast, by `give` as a commission's hand-over
    is: one taken from stock, the scene's result `"handed"`. Unchanged when it collects nothing or the shop holds none."""
    remedy = scene.collects
    if remedy is None or state.held(remedy) == 0:
        return state
    return give(take(state, ((remedy, 1),)), world, Open(scene.id, state.day, owes=remedy, outcome="handed"))
