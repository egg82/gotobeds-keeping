"""Someone asking outright for night work (story bible, "Never asked, never owed"): an ask visit's opening stops short
of the asking, and the player picks how it ends, such as letting the patron finish or asking for a keeping themself. A
visit may offer one pick: the other answer is letting it go.

`Choose(visit, pick)`: takes the pick whose `outcome` is `pick` from the ask visit at the counter. Free, in any slot.
The visit leaves the counter (its beat goes behind the player, its `hangs` rings go on the wall) and is owed the work
its `on_outcome[pick]` reply promises, due `due_in_days` from today, exactly as a serve that owes it (`visits.py`):
a keeping's `asker` is recorded as having asked for it and the ring is threaded at night (`back_room/night.py`); a
releasing is done at night (`back_room/release.py`). Refused: `not_here` (`visit` is not the ask visit at the counter), then
`unknown_pick`, then `daylight_pick` (its reply performs a daylight form, which `Daylight` does: `daylight.py`), then
`back_room_sealed` (`visits.owe`).
A pick whose reply is marked `concludes` (Lettice's two cups) owes no work and performs no form, and concludes the
visit as it is chosen, as a serve with no remedy owed concludes a diagnosis: its `outcome` is the result, the visit concludes on that
reply (`visits.py`, `concluded`) and its beat goes behind the player.
Letting an ask visit go (`Next`, or ending the slot) records `"left"` and promises nothing. Refused `already_owed` once
the pick has been taken. A pick whose reply has `terms` keeps the visit at the counter while they are asked.

`Terms(visit, term)`: takes term `term` for the night job `visit` while its terms are being asked (`terms.py`). Free,
in any slot. If the visit is at the counter its beat goes behind the player. Refused: `not_asking` (no commission for
`visit` is asking terms), then `unknown_term` (`term` is not among those `offered` now)."""


from dataclasses import replace

from ..back_room.wall import hang
from ..commands import Choose, Terms
from ..errors import Refused
from ..state import State
from . import terms
from .order import behind, counter
from .visits import concluded, meet, owe, visit_of
from ..world import World


def choose(state: State, world: World, command: Choose) -> State:
    visit = visit_of(world, command.visit)
    if visit is None or visit.kind != "ask" or counter(state, world) != command.visit:
        raise Refused("not_here")
    if any(o.visit == visit.id for o in state.ledger):
        raise Refused("already_owed")
    reply = visit.on_outcome.get(command.pick)
    if reply is None or all(p.outcome != command.pick for p in visit.picks):
        raise Refused("unknown_pick")
    if reply.daylight is not None:
        raise Refused("daylight_pick")
    if reply.concludes:
        after = hang(meet(state, world, visit.id), world, visit)
        after = concluded(replace(after, results=(*after.results, (visit.id, command.pick))), world, visit, reply)
        return behind(after, state, world)
    after = owe(hang(meet(state, world, visit.id), world, visit), world, visit, reply, command.pick)
    return after if reply.terms else behind(after, state, world)


def ask_terms(state: State, world: World, command: Terms) -> State:
    entry = terms.asking(state, command.visit)
    if entry is None:
        raise Refused("not_asking")
    if all(t.id != command.term for t in terms.offered(state, world, entry)):
        raise Refused("unknown_term")
    after = terms.take(state, entry, command.term)
    return behind(after, state, world) if counter(state, world) == command.visit else after
