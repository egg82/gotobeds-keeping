"""What a new day finds as it is entered, by a night's end or a wait: every commission past its due day lapses
(`counter/visits.py`), every ring past its last day gives way (`back_room/wall.py`), then what a sourcing asked for
arrives (`supply/source.py`), and then the ending is fixed if this dawn reaches it (`endings/pick.py`: the ending day, or
the walk's dawn, once a return queued for the morning has played), so the rest of that day is already played after it.
The one step both take, so a preview and its command see the same dawn. Once an ending is fixed a dawn finds nothing
(`endings/after.py`)."""

from ..back_room.wall import give_way
from ..counter.visits import expire
from ..endings.after import frozen
from ..endings.pick import fix
from ..state import State
from ..supply.source import arrive
from ..world import World


def dawn(state: State, world: World) -> State:
    """`state`, just entered on a new day, with what that day finds past due gone."""
    if frozen(state):
        return state
    return fix(arrive(give_way(expire(state, world), world), world), world)
