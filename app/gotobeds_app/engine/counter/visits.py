"""Visits and scenes played from content (docs/systems/engine.md, "Day and slots"): what the beat at the counter does, and
what the player does with it and with the ledger. The order they come in is `order.py`'s.

Commands (refusals checked in the order listed; a refusal changes nothing):

- `Next()`: the beat at the counter goes without the player acting (checked content places each visit once, so a
  visit opens at most one commission). A diagnosis visit opens a commission on the ledger,
  `Open(visit, due)` with `due` = today + `due_in_days`, or, with no `due_in_days`, records `"left"` (an ordinary
  customer, `customers.py`, also goes on `State.let_down`, `lapsing/pool_echo.py`, unless it goes before reaching the counter:
  then it records nothing); a trade or ask
  visit records `"left"`, unless it `settles` (it makes its trade at no hours: `settle_trade`); a scene records `"seen"`
  and writes its `step` (`endings/after.py`), its cast taking one of what it `collects` when held. A visit's `hangs` rings go on the wall (`back_room/wall.py`). Costs no hours. Refused `nothing_here` when the counter is empty.
- `Serve(visit, condition, remedy)`: commits a diagnosis, `world.cases[visit.case].serve(condition, remedy)`, for
  `visit`, which is the diagnosis visit at the counter or an open commission not yet owed. Free, in any slot (an
  ordinary customer's serve takes `customers.SERVE_HOURS` of the slot, the remedy made up there and then), and if
  the visit was at the counter its beat goes behind the player; its `hangs` rings go on the wall; the condition and
  remedy go on `State.diagnosed`, for its case record. When the returned
  `outcome` id's `on_outcome` entry names neither `hands_over` nor `works`, it records the outcome as the result (cured
  or worsened alike; the entry says what it means), removes the commission from the ledger and moves the patron's
  trust by its `meets` (`standing/patrons.py`); a `lets_go` there is the villager letting go of that keeping
  (`back_room/wall.py`). When the entry names one, the visit is not concluded: it is owed, as
  `Open(visit, due, owes=hands_over, outcome, works, releases, forgets)` in the commission's place on the ledger, or appended
  with `due` = today + `due_in_days` when it was not on the ledger (checked content gives every visit that can owe a
  due day). Served at the counter while the shop holds one of a `hands_over` remedy (stock holds only what is not set
  aside), it is handed over at once, as `HandOver` does, unless the reply asks `terms`; otherwise the villager calls
  back once one is set aside for them (`aside.py`). It lapses as any commission does; a ring it owes is threaded at night (`back_room/night.py`), and its
  `asker` is recorded as having asked for it (`standing/patrons.py`); a releasing it owes is done at night
  (`back_room/release.py`), and a forgetting it owes burnt at night (`back_room/forgetting.py`). Owing leaves stock untouched. When the reply has `terms`, they are asked (`terms.py`): a visit
  served at the counter stays there until a term is taken or it is let go (`Next` closes the asking on nothing). Refused: `not_here` (the visit is neither at the counter as a
  diagnosis visit nor open on the ledger), `already_owed` (it is owed), for an ordinary customer `slot_closed` and
  `not_enough_hours` as a `Wait` of its hours would be, the minigame's own code for a bad step
  (`unknown_condition`, `unknown_remedy`), `fizzled` (the grimoire does not list that remedy for that condition:
  nothing is given and the player may try again), `back_room_sealed` (the outcome owes a night's work and the
  Assessor's seal leaves no open night before its due day: nothing is given and the player may choose again),
  `night_too_short` (tonight is the last open night before its due day, fewer than a working's hours are left, and a
  stay-up can't make them up: none after a releasing or before one), `not_known_in_time`, `no_counter_time` or `book_away` (it owes a
  counter remedy the shop holds none of, and through its due day the recipe isn't known, the hours lack or the book is away: `finish_refusal`).
- `HandOver(visit)`: hands an owed visit its remedy. Free, in any slot. Takes one of `owes` from stock (none when one is
  set aside for it, `aside.py`), removes the commission from the ledger, records its `outcome` as the result and moves
  the patron's trust by that outcome's `meets`. A scene at the counter whose `cast` holds the visit's villager (back for
  it) goes as by `Next()` (`hand_over.py`). Refused `not_owed` (no commission for `visit` owes a remedy), then
  `not_in_stock` (the shop holds none). The page never sends it: a beat going hands over what is set aside (`taken`). With nothing set aside
  and the counter empty, the visit's return scene is played by the hand-over (`hand_over.py`).
- `Trade(visit)`: takes the trade the trade visit at the counter offers (a `settles` visit makes it as `Next()` lets it
  go, and still accepts this one, so a log that traded it replays). Costs `TRADE_HOURS` of the slot, refused as a
  `Wait` of that many hours would be (`slot_closed`, `not_enough_hours`); then refused `not_in_stock` when the shop
  holds none of the remedies in `wants`. It takes one of the first remedy in `wants` order the shop holds, puts one of
  each `offers` ingredient in stock, records `"traded"` and puts the beat behind the player. Refused `not_here` first
  when `visit` is not the trade visit at the counter.
- `EndSlot()`: every beat still ahead in the slot goes as by `Next()`, in order, then the next slot is entered.
- `WaitFor(target)`: the beats ahead today go as by `Next()`. Refused `played_day_between` (after the calendar's own
  refusals) when a played day falls after today and before the arrival day: a wait never passes a day the story fills.

Deadlines: a commission is servable through the end of its `due` day. When a day is entered (by `EndSlot` from the
night or by `WaitFor`), every commission whose `due` is before that day and has nothing set aside leaves the ledger, recording `"none"`, in
ledger order; one that was owed work is a promise broken, and its patron's trust falls. `preview_wait`'s `due` lists `Due(day=due, kind="commission", ref=visit)` for each open commission
whose `due` falls on the days the wait passes, in day then ledger order.

`counter(state, world)` is the id of the beat at the counter, or None. `results` and `ledger` on `State` are the
record content keys consequences on later; nothing here reads a beat's text.
"""

from ..commands import Serve, Trade
from ..day import SLOT_HOURS, Slot
from ..errors import Refused
from ..slots import is_shut, spend
from ..supply.finish import finish_refusal
from ..back_room.wall import choose_lapse, hang, let_go
from ..content import Reply, Visit
from ..endings.after import scene_step
from ..marsh.written import note_written
from .lapsing.lapse import lapse
from .lapsing.pool_echo import note_echo, note_let_down
from .wants import put_up
from .customers import serve_hours
from ..standing.first_case import note_first_case
from .order import behind, counter, gone, showing
from ..standing.patrons import kept, record_asker
from ..standing.you import earn_name
from ..state import Open, State, replace
from ..stock import collect, put, take
from . import terms
from ..world import World

TRADE_HOURS = 1
"""Hours a trade takes: a tuning placeholder, not yet playtested."""


def visit_of(world: World, beat: str) -> Visit | None:
    """The visit with id `beat`; None for a scene."""
    return next((v for v in world.content.visits if v.id == beat), None)


def _record(state: State, beat: str, result: str) -> State:
    return replace(state, results=(*state.results, (beat, result)))


def _seen(state: State, world: World, beat: str) -> State:
    """The scene `beat` recorded `"seen"`, its cast letting go of its `lets_go` ring and taking what it `collects`, and its `step`."""
    scene = next((s for s in world.content.scenes if s.id == beat), None)
    after = note_echo(_record(note_written(state, world, beat), beat, "seen"), world, beat)
    ring = scene.lets_go if scene is not None else None
    for holder in scene.cast if scene is not None and ring is not None else ():
        after = let_go(after, ring or "", holder)
    return after if scene is None else scene_step(collect(put_up(after, world, beat), scene.collects), world, scene)


def go(state: State, world: World, beat: str) -> State:
    """The beat goes without the player acting, as `Next()` says, and its villager takes what is set aside for them
    (`taken`). A beat that went unreached before and has now reached the counter is no longer listed in `State.passed`."""
    state = replace(state, passed=tuple(b for b in state.passed if b != beat))
    after = taken(_go(meet(state, world, beat), world, beat), world, beat)
    own = world.content.returning.get(beat)
    return after if own is None else replace(after, returned=(after.day, world.content.visit_by_id[own].villager))


def meet(state: State, world: World, beat: str) -> State:
    """`state` with the villager of `beat`, or its scene's cast, listed in `State.met`, each once."""
    visit, scene = visit_of(world, beat), world.content.scene_by_id.get(beat)
    who = (visit.villager,) if visit is not None else scene.cast if scene is not None else ()
    return replace(state, met=(*state.met, *(w for w in dict.fromkeys(who) if w not in state.met)))


def give(state: State, world: World, entry: Open) -> State:
    """`state` with the owed commission `entry` concluded by its hand-over: off the ledger, its `outcome` the result,
    and what that outcome meets paid (`concluded`). Stock is the caller's."""
    after = replace(state, results=(*state.results, (entry.visit, entry.outcome or "")),
                    ledger=tuple(o for o in state.ledger if o is not entry))
    visit = visit_of(world, entry.visit)
    return after if visit is None else concluded(after, world, visit, visit.on_outcome[entry.outcome or ""])


def taken(state: State, world: World, beat: str) -> State:
    """`state` once the beat `beat` has gone, with each remedy set aside for its villager handed over
    (docs/decisions/counter.md, "A promised remedy is set aside, and collected"): a return scene's own visit's, or, for
    any other visit or scene of theirs, every one set aside for the visit's villager or the scene's cast."""
    content = world.content
    own = content.returning.get(beat)
    visit, scene = content.visit_by_id.get(beat), content.scene_by_id.get(beat)
    who: set[str] = {visit.villager} if visit is not None else set(scene.cast) if scene is not None else set()
    for entry in state.ledger:
        if entry.set_aside and (entry.visit == own if own is not None else content.visit_by_id[entry.visit].villager in who):
            state = give(state, world, entry)
    return state


def _go(state: State, world: World, beat: str) -> State:
    visit = visit_of(world, beat)
    if visit is None:
        return _seen(state, world, beat)
    if any(o.visit == beat for o in state.ledger):
        return terms.close(state, world, beat)
    if visit.settles:
        return settle_trade(state, visit)
    state = hang(state, world, visit)
    if visit.kind == "diagnosis" and visit.due_in_days is not None:
        return replace(state, ledger=(*state.ledger, Open(beat, state.day + visit.due_in_days)))
    return note_let_down(_record(state, beat, "left"), world, beat, "left", state.day)


def let_go_one(state: State, world: World) -> tuple[str, State] | None:
    """The beat at the counter and the state once it has gone as by `Next()`, or None when the counter is empty."""
    at = showing(state, world)
    return None if at is None else (at[1], gone(go(state, world, at[1]), world, at))


def next_beat(state: State, world: World) -> State:
    gone = let_go_one(state, world)
    if gone is None:
        raise Refused("nothing_here")
    return gone[1]


def lapsing(state: State, day: int) -> tuple[Open, ...]:
    """The open commissions that resolve to `"none"` on entering `day`: those due before it with nothing set aside for
    them, in ledger order."""
    return tuple(o for o in state.ledger if o.due < day and not o.set_aside)


def expire(state: State, world: World) -> State:
    """On entering a day: every commission due before it lapses (`lapsing/lapse.py`)."""
    return lapse(state, world, lapsing(state, state.day))


def played_between(world: World, today: int, arrival: int) -> bool:
    """A played day falls after `today` and before `arrival`."""
    return any(today < d.day < arrival for d in world.content.days.played)


def night_open(state: State, world: World, due: int) -> bool:
    """Some night from today's through `due`'s is open: work owed at night can still be done."""
    return any(not is_shut(state, world, d, Slot.NIGHT) for d in range(state.day, due + 1))


def night_fits(state: State, world: World, due: int, reply: Reply) -> bool:
    """A night from today's through `due`'s has a working's hours for `reply`'s work: a later open night, tonight before
    it starts, or tonight with the hours left or a stay-up to add them (none once tomorrow's morning is slept, and a
    releasing can't follow one)."""
    if any(not is_shut(state, world, d, Slot.NIGHT) for d in range(state.day + 1, due + 1)):
        return True
    if state.slot is not Slot.NIGHT or state.hours_left >= SLOT_HOURS[Slot.NIGHT]:
        return True
    return reply.releases is None and state.day + 1 not in state.slept


def due_of(state: State, world: World, visit: Visit) -> int:
    """The day `visit`'s work falls due: its commission's, or `due_in_days` from today when it is not on the ledger (a
    pool visit's, the pool's `promise_days`)."""
    opened = next((o for o in state.ledger if o.visit == visit.id), None)
    if opened is not None:
        return opened.due
    pool = world.content.customers
    return state.day + (visit.due_in_days or ((pool.promise_days or 0) if pool is not None and visit.id in pool.visits else 0))


def owe(state: State, world: World, visit: Visit, reply: Reply, outcome: str) -> State:
    """`visit` owed the work `reply` promises: in its commission's place on the ledger, or appended due `due_in_days`
    from today; a keeping promised records who asked for it. Refused `back_room_sealed` when the work is a night's and
    the Assessor's seal leaves no open night before it falls due, then `night_too_short` when the last open night lacks
    a working's hours (`night_fits`), and for a counter remedy with none held `not_known_in_time`, `no_counter_time` or
    `book_away` as `supply/finish.py`'s `finish_refusal` says: the shop never takes work it cannot do."""
    opened = next((o for o in state.ledger if o.visit == visit.id), None)
    due = due_of(state, world, visit)
    if reply.at_night and not night_open(state, world, due):
        raise Refused("back_room_sealed")
    if reply.at_night and not night_fits(state, world, due, reply):
        raise Refused("night_too_short")
    refusal = finish_refusal(state, world, due, reply.hands_over) if reply.hands_over is not None and state.held(reply.hands_over) == 0 else None
    if refusal is not None:
        raise Refused(refusal)
    owed = Open(visit.id, due, reply.hands_over, outcome, reply.works, reply.releases, reply.calls, reply.forgets,
                asking=bool(reply.terms))
    if reply.works is not None and reply.asker is not None:
        state = record_asker(state, reply.works, reply.asker)
    if opened is None:
        return replace(state, ledger=(*state.ledger, owed))
    return replace(state, ledger=tuple(owed if o.visit == visit.id else o for o in state.ledger))


def concluded(state: State, world: World, visit: Visit, reply: Reply) -> State:
    """`state` once `visit` concludes with `reply`: the patron's trust moved by what it met, the name earned by a
    remedy of the player's own recipe, what the villager `pays` put in stock, the villager letting go of the keeping `reply.lets_go`
    names, and the ring `reply.lapses` names chosen to give way (`back_room/wall.py`)."""
    after = choose_lapse(put(earn_name(kept(state, world, visit, reply), world, reply), reply.pays), reply.lapses)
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
    hours = serve_hours(world, visit.id)
    state = meet(spend(state, world, hours) if hours else state, world, visit.id)
    outcome = world.cases[visit.case].serve(command.condition, command.remedy)
    reply = visit.on_outcome.get(outcome)
    after = replace(hang(state, world, visit), diagnosed=(*state.diagnosed, (visit.id, command.condition, command.remedy)))
    if reply is not None and reply.owes_work:
        after = owe(after, world, visit, reply, outcome)
        if at_counter and reply.hands_over is not None and not reply.terms and after.held(reply.hands_over) > 0:
            after = give(take(after, ((reply.hands_over, 1),)), world, next(o for o in after.ledger if o.visit == visit.id))
    else:
        after = replace(_record(after, visit.id, outcome), ledger=tuple(o for o in state.ledger if o.visit != visit.id))
        after = note_first_case(after, world, visit, outcome)
        after = concluded(after, world, visit, reply) if reply is not None else after
    stays = terms.asking(after, visit.id) is not None
    return behind(after, state, world) if at_counter and not stays else after


def owed(state: State, visit: str) -> Open | None:
    """The commission for `visit` that owes a counter remedy, or None."""
    return next((o for o in state.ledger if o.visit == visit and o.owes is not None), None)


def trade(state: State, world: World, command: Trade) -> State:
    visit = visit_of(world, command.visit)
    if visit is None or visit.kind != "trade" or counter(state, world) != command.visit:
        raise Refused("not_here")
    after = meet(spend(state, world, TRADE_HOURS), world, visit.id)
    price = next((r for r in visit.wants if state.held(r) > 0), None)
    if price is None:
        raise Refused("not_in_stock")
    return behind(_record(_exchange(after, visit, price), visit.id, "traded"), state, world)


def _exchange(state: State, visit: Visit, price: str | None) -> State:
    """`state` with one of `price` (none when None) taken and one of each of the visit's `offers` put in stock."""
    return put(state if price is None else take(state, ((price, 1),)), tuple((x, 1) for x in visit.offers))


def settle_trade(state: State, visit: Visit) -> State:
    """A settling trade visit going: the trade made at no hours, `"traded"`; the shop holding none of `wants`, the
    `offers` come in all the same and it records `"left"`."""
    price = next((r for r in visit.wants if state.held(r) > 0), None)
    return _record(_exchange(state, visit, price), visit.id, "left" if price is None else "traded")
