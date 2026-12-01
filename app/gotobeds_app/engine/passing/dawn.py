"""What a new day finds as it is entered, by a night's end or a wait: every commission past its due day lapses
(`counter/visits.py`), then every ring past its last day gives way (`back_room/wall.py`). The one step both take, so a
preview and its command see the same dawn."""

from ..back_room.wall import give_way
from ..counter.visits import expire
from ..state import State
from ..world import World


def dawn(state: State, world: World) -> State:
    """`state`, just entered on a new day, with what that day finds past due gone."""
    return give_way(expire(state, world))
