"""Someone asking outright for night work (story bible, "Never asked, never owed"): an ask visit's opening stops short
of the asking, and the player picks how it ends, such as letting the patron finish or asking for a keeping themself. A
visit may offer one pick: the other answer is letting it go.

`Choose(visit, pick)`: takes the pick whose `outcome` is `pick` from the ask visit at the counter. Free, in any slot.
The visit leaves the counter (its beat goes behind the player, its `hangs` rings go on the wall) and is owed the work
its `on_outcome[pick]` reply promises, due `due_in_days` from today, exactly as a serve that owes it (`visits.py`):
a keeping's `asker` is recorded as having asked for it and the ring is threaded at night (`back_room/night.py`); a
releasing is done at night (`back_room/release.py`). Refused: `not_here` (`visit` is not the ask visit at the counter), then
`unknown_pick`, then `back_room_sealed` (`visits.owe`).
Letting an ask visit go (`Next`, or ending the slot) records `"left"` and promises nothing."""

from dataclasses import replace

from ..back_room.wall import hang
from ..commands import Choose
from ..errors import Refused
from ..state import State
from .visits import behind, counter, owe, visit_of
from ..world import World


def choose(state: State, world: World, command: Choose) -> State:
    visit = visit_of(world, command.visit)
    if visit is None or visit.kind != "ask" or counter(state, world) != command.visit:
        raise Refused("not_here")
    reply = visit.on_outcome.get(command.pick)
    if reply is None or all(p.outcome != command.pick for p in visit.picks):
        raise Refused("unknown_pick")
    after = owe(hang(state, world, visit), world, visit, reply, command.pick)
    return replace(after, beat=behind(state, world))
