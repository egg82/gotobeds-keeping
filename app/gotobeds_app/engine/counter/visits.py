"""Visits and scenes played from content (docs/systems.md, "Day and slots"; docs/decisions.md, "Every played day is
worth playing"): the beats a played day places in each slot come to the counter one at a time, in data order.

The beats of a slot are `PlayedDay.beats[slot]` for the played day whose `day` is the state's day; a day that is not
played has no beats in any slot. A morning the shopkeeper sleeps through (`State.asleep`) has none: its beats come
back later, ahead of the afternoon's own. `State.beat` counts the current slot's beats behind the player and is 0 on entering
any slot. The beat at the counter is the first not behind whose scene `when` holds now (`passing/beat_state.py`; one
that does not is passed over, records nothing, and may come later in the slot if it then holds); once none is left,
the counter is empty. A slot the calendar
closes keeps its beats: they come to the counter as in any slot, but nothing there may spend hours.

Commands (refusals checked in the order listed; a refusal changes nothing):

- `Next()`: the beat at the counter goes without the player acting (checked content places each visit once, so a
  visit opens at most one commission). A diagnosis visit opens a commission on the ledger,
  `Open(visit, due)` with `due` = today + `due_in_days`, or, with no `due_in_days`, records `"left"`; a trade or ask
  visit records `"left"`; a scene records `"seen"` and writes its `step` (`endings/after.py`). A visit's `hangs` rings go on
  the wall (`back_room/wall.py`). Costs no hours. Refused `nothing_here` when the counter is empty.
- `Serve(visit, condition, remedy)`: commits a diagnosis, `world.cases[visit.case].serve(condition, remedy)`, for
  `visit`, which is the diagnosis visit at the counter or an open commission not yet owed. Free, in any slot, and if
  the visit was at the counter its beat goes behind the player; its `hangs` rings go on the wall; the condition and
  remedy go on `State.diagnosed`, for its case record. When the returned
  `outcome` id's `on_outcome` entry names neither `hands_over` nor `works`, it records the outcome as the result (cured
  or worsened alike; the entry says what it means), removes the commission from the ledger and moves the patron's
  trust by its `meets` (`standing/patrons.py`); a `lets_go` there is the villager letting go of that keeping
  (`back_room/wall.py`). When the entry names one, the visit is not concluded: it is owed, as
  `Open(visit, due, owes=hands_over, outcome, works, releases, forgets)` in the commission's place on the ledger, or appended
  with `due` = today + `due_in_days` when it was not on the ledger (checked content gives every visit that can owe a
  due day). It lapses as any commission does; a ring it owes is threaded at night (`back_room/night.py`), and its
  `asker` is recorded as having asked for it (`standing/patrons.py`); a releasing it owes is done at night
  (`back_room/release.py`), and a forgetting it owes burnt at night (`back_room/forgetting.py`). Stock is untouched. When the reply has `terms`, they are asked (`terms.py`): a visit
  served at the counter stays there until a term is taken or it is let go (`Next` closes the asking on nothing). Refused: `not_here` (the visit is neither at the counter as a
  diagnosis visit nor open on the ledger), `already_owed` (it is owed), the minigame's own code for a bad step
  (`unknown_condition`, `unknown_remedy`), `fizzled` (the grimoire does not list that remedy for that condition:
  nothing is given and the player may try again), `back_room_sealed` (the outcome owes a night's work and the
  Assessor's seal leaves no open night before its due day: nothing is given and the player may choose again).
- `HandOver(visit)`: hands an owed visit its remedy. Free, in any slot. Takes one of `owes` from stock, removes the
  commission from the ledger, records its `outcome` as the result and moves the patron's trust by that outcome's
  `meets`. Refused `not_owed` (no commission for `visit` owes a remedy), then `not_in_stock` (the shop holds none).
- `Trade(visit)`: takes the trade the trade visit at the counter offers. Costs `TRADE_HOURS` of the slot, refused as a
  `Wait` of that many hours would be (`slot_closed`, `not_enough_hours`); then refused `not_in_stock` when the shop
  holds none of the remedies in `wants`. It takes one of the first remedy in `wants` order the shop holds, puts one of
  each `offers` ingredient in stock, records `"traded"` and puts the beat behind the player. Refused `not_here` first
  when `visit` is not the trade visit at the counter.
- `EndSlot()`: every beat still ahead in the slot goes as by `Next()`, in order, then the next slot is entered.
- `WaitFor(target)`: the beats ahead today go as by `Next()`. Refused `played_day_between` (after the calendar's own
  refusals) when a played day falls after today and before the arrival day: a wait never passes a day the story fills.

Deadlines: a commission is servable through the end of its `due` day. When a day is entered (by `EndSlot` from the
night or by `WaitFor`), every commission whose `due` is before that day leaves the ledger, recording `"none"`, in
ledger order; one that was owed work is a promise broken, and its patron's trust falls. `preview_wait`'s `due` lists `Due(day=due, kind="commission", ref=visit)` for each open commission
whose `due` falls on the days the wait passes, in day then ledger order.

`counter(state, world)` is the id of the beat at the counter, or None. `results` and `ledger` on `State` are the
record content keys consequences on later; nothing here reads a beat's text.
"""

from dataclasses import replace

from ..commands import HandOver, Serve, Trade
from ..day import ORDER, Slot
from ..errors import Refused
from ..marsh.assessor import riders
from ..marsh.figure import at_dawn, reports
from ..slots import is_shut, spend
from ..back_room.wall import hang, let_go
from ..content import Reply, Visit
from ..endings.after import beats_on, scene_step
from ..passing.beat_state import comes
from ..standing.patrons import broken, kept, record_asker
from ..standing.you import earn_name
from ..state import Open, State
from ..stock import put, take
from . import terms
from ..world import World

TRADE_HOURS = 1
"""Hours a trade takes: a tuning placeholder, not yet playtested."""


def placed(world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The beats content places in `slot` on `day`."""
    for played in world.content.days.played:
        if played.day == day:
            return played.beats[slot]
    return ()


def _with_riders(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The placed beats; on any morning, Ebba at the back step ahead of them; on a played day's morning, the Assessor's
    scenes and the report of Ebba's post riding along after them (`marsh/assessor.py`, `marsh/figure.py`)."""
    here = placed(world, day, slot)
    if slot is not Slot.MORNING:
        return here
    dawn = at_dawn(state, world, day)
    if not any(d.day == day for d in world.content.days.played):
        return dawn + here
    return dawn + here + riders(state, world, day) + reports(state, world, day)


def slot_beats(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The beats that come in `slot` on `day`, in order: none in a morning slept through, whose beats come ahead of the
    afternoon's own; on a played day's morning, the Assessor's scenes ride along after its placed beats. Around an ending,
    what of them comes is `endings/after.py`'s."""
    if state.asleep(day, slot):
        return ()
    if slot is Slot.AFTERNOON and state.asleep(day, Slot.MORNING):
        return (beats_on(state, world, day, Slot.MORNING, _with_riders(state, world, day, Slot.MORNING))
                + beats_on(state, world, day, slot, placed(world, day, slot)))
    return beats_on(state, world, day, slot, _with_riders(state, world, day, slot))


def _at(state: State, world: World) -> tuple[int, str] | None:
    """The beat at the counter and its index in the slot: the first not behind the player whose `when` holds now."""
    beats = slot_beats(state, world, state.day, state.slot)
    return next(((i, beats[i]) for i in range(state.beat, len(beats)) if comes(state, world, beats[i])), None)


def counter(state: State, world: World) -> str | None:
    """The id of the beat at the counter (a visit or scene id), or None when the slot's beats are all behind or none
    still ahead comes now (a scene whose `when` does not hold is passed over, `passing/beat_state.py`)."""
    at = _at(state, world)
    return None if at is None else at[1]


def behind(state: State, world: World) -> int:
    """`State.beat` once the beat at the counter is behind the player."""
    at = _at(state, world)
    return state.beat if at is None else at[0] + 1


def visit_of(world: World, beat: str) -> Visit | None:
    """The visit with id `beat`; None for a scene."""
    return next((v for v in world.content.visits if v.id == beat), None)


def _record(state: State, beat: str, result: str) -> State:
    return replace(state, results=(*state.results, (beat, result)))


def _seen(state: State, world: World, beat: str) -> State:
    """The scene `beat` recorded `"seen"`, its cast letting go of the ring its `lets_go` names, and what its `step` writes."""
    scene = next((s for s in world.content.scenes if s.id == beat), None)
    after = _record(state, beat, "seen")
    ring = scene.lets_go if scene is not None else None
    for holder in scene.cast if scene is not None and ring is not None else ():
        after = let_go(after, ring or "", holder)
    return after if scene is None else scene_step(after, world, scene)


def go(state: State, world: World, beat: str) -> State:
    """The beat goes without the player acting, as `Next()` says."""
    visit = visit_of(world, beat)
    if visit is None:
        return _seen(state, world, beat)
    if any(o.visit == beat for o in state.ledger):
        return terms.close(state, world, beat)
    state = hang(state, world, visit)
    if visit.kind == "diagnosis" and visit.due_in_days is not None:
        return replace(state, ledger=(*state.ledger, Open(beat, state.day + visit.due_in_days)))
    return _record(state, beat, "left")


def let_go_one(state: State, world: World) -> tuple[str, State] | None:
    """The beat at the counter and the state once it has gone as by `Next()`, or None when the counter is empty."""
    at = _at(state, world)
    return None if at is None else (at[1], replace(go(state, world, at[1]), beat=at[0] + 1))


def next_beat(state: State, world: World) -> State:
    gone = let_go_one(state, world)
    if gone is None:
        raise Refused("nothing_here")
    return gone[1]


def let_go_slot(state: State, world: World) -> State:
    """Every beat still to come in the current slot goes as by `Next()`, one at a time."""
    while (gone := let_go_one(state, world)) is not None:
        state = gone[1]
    return terms.close(state, world)


def let_go_day(state: State, world: World) -> State:
    """Every beat still to come today, this slot and the later ones, goes as by `Next()`, one at a time."""
    state = let_go_slot(state, world)
    for slot in ORDER[ORDER.index(state.slot) + 1:]:
        for beat in slot_beats(state, world, state.day, slot):
            state = go(state, world, beat) if comes(state, world, beat) else state
    return state


def lapsing(state: State, day: int) -> tuple[Open, ...]:
    """The open commissions that resolve to `"none"` on entering `day`: those due before it, in ledger order."""
    return tuple(o for o in state.ledger if o.due < day)


def expire(state: State, world: World) -> State:
    """On entering a day: every commission due before it leaves the ledger, recording `"none"`; each one owed work
    is a broken promise to its patron."""
    gone = lapsing(state, state.day)
    after = replace(state, ledger=tuple(o for o in state.ledger if o.due >= state.day),
                    results=(*state.results, *((o.visit, "none") for o in gone)))
    for o in gone:
        visit = visit_of(world, o.visit)
        if o.promised and visit is not None:
            after = broken(after, world, visit)
    return after


def played_between(world: World, today: int, arrival: int) -> bool:
    """A played day falls after `today` and before `arrival`."""
    return any(today < d.day < arrival for d in world.content.days.played)


def night_open(state: State, world: World, due: int) -> bool:
    """Some night from today's through `due`'s is open: work owed at night can still be done."""
    return any(not is_shut(state, world, d, Slot.NIGHT) for d in range(state.day, due + 1))


def due_of(state: State, visit: Visit) -> int:
    """The day `visit`'s work falls due: its commission's, or `due_in_days` from today when it is not on the ledger."""
    opened = next((o for o in state.ledger if o.visit == visit.id), None)
    return opened.due if opened is not None else state.day + (visit.due_in_days or 0)


def owe(state: State, world: World, visit: Visit, reply: Reply, outcome: str) -> State:
    """`visit` owed the work `reply` promises: in its commission's place on the ledger, or appended due `due_in_days`
    from today; a keeping promised records who asked for it. Refused `back_room_sealed` when the work is a night's and
    the Assessor's seal leaves no open night before it falls due: the shop never takes work it cannot do."""
    opened = next((o for o in state.ledger if o.visit == visit.id), None)
    due = due_of(state, visit)
    if reply.at_night and not night_open(state, world, due):
        raise Refused("back_room_sealed")
    owed = Open(visit.id, due, reply.hands_over, outcome, reply.works, reply.releases, reply.calls, reply.forgets,
                asking=bool(reply.terms))
    if reply.works is not None and reply.asker is not None:
        state = record_asker(state, reply.works, reply.asker)
    if opened is None:
        return replace(state, ledger=(*state.ledger, owed))
    return replace(state, ledger=tuple(owed if o.visit == visit.id else o for o in state.ledger))


def concluded(state: State, world: World, visit: Visit, reply: Reply) -> State:
    """`state` once `visit` concludes with `reply`: the patron's trust moved by what it met, the name earned by an
    off-book remedy, what the villager `pays` put in stock, and the villager letting go of the keeping `reply.lets_go`
    names (`back_room/wall.py`)."""
    after = put(earn_name(kept(state, world, visit, reply), reply), reply.pays)
    return after if reply.lets_go is None else let_go(after, reply.lets_go, visit.villager)


def serve(state: State, world: World, command: Serve) -> State:
    visit = visit_of(world, command.visit)
    at_counter = counter(state, world) == command.visit
    if visit is None or visit.case is None or visit.kind != "diagnosis":
        raise Refused("not_here")
    opened = next((o for o in state.ledger if o.visit == visit.id), None)
    if not at_counter and opened is None:
        raise Refused("not_here")
    if opened is not None and opened.promised:
        raise Refused("already_owed")
    outcome = world.cases[visit.case].serve(command.condition, command.remedy)
    reply = visit.on_outcome.get(outcome)
    after = replace(hang(state, world, visit), diagnosed=(*state.diagnosed, (visit.id, command.condition, command.remedy)))
    if reply is not None and reply.owes_work:
        after = owe(after, world, visit, reply, outcome)
    else:
        after = replace(_record(after, visit.id, outcome), ledger=tuple(o for o in state.ledger if o.visit != visit.id))
        after = concluded(after, world, visit, reply) if reply is not None else after
    stays = terms.asking(after, visit.id) is not None
    return replace(after, beat=behind(state, world)) if at_counter and not stays else after


def owed(state: State, visit: str) -> Open | None:
    """The commission for `visit` that owes a counter remedy, or None."""
    return next((o for o in state.ledger if o.visit == visit and o.owes is not None), None)


def hand_over(state: State, world: World, command: HandOver) -> State:
    entry = owed(state, command.visit)
    if entry is None or entry.owes is None or entry.outcome is None:
        raise Refused("not_owed")
    after = take(state, ((entry.owes, 1),))
    after = replace(_record(after, entry.visit, entry.outcome), ledger=tuple(o for o in state.ledger if o is not entry))
    visit = visit_of(world, entry.visit)
    if visit is None:
        return after
    return concluded(after, world, visit, visit.on_outcome[entry.outcome])


def trade(state: State, world: World, command: Trade) -> State:
    visit = visit_of(world, command.visit)
    if visit is None or visit.kind != "trade" or counter(state, world) != command.visit:
        raise Refused("not_here")
    after = spend(state, world, TRADE_HOURS)
    price = next((r for r in visit.wants if state.held(r) > 0), None)
    if price is None:
        raise Refused("not_in_stock")
    after = put(take(after, ((price, 1),)), tuple((x, 1) for x in visit.offers))
    return replace(_record(after, visit.id, "traded"), beat=behind(state, world))
