"""A way's shown point of no return comes true (docs/decisions/trust.md, "A way's page shows when it can no longer be
finished"): a way the engine called closed before a command is still closed after it, so it is never finished; no visit
that could finish it comes to the counter once it reads closed (the finishing piece's beat, or the visit offering that
beat again, with the rest of the piece's `when` already holding); when the visit it named as the last chance settles
unserved, the way is closed from then on, as it is once a day past that chance's date begins with it unserved, while
before that date time passing alone never closes it; and a way never closes through a visit that was not on the
calendar the moment before, so "Still open" never turns into "Too late to finish" unseen.

Every reading is the page's own, `reach`, its last chance read only when a command settles a visit unserved, a day
passes or a way closes, the cases its checks need. Open or closed is read once per state: a run's next command starts
from the state this one ended in, so the last readings are kept with the state and content they were read from (a run
builds its `World` afresh each step)."""

from gotobeds_app.engine import (
    Content, Reach, State, When, World, counter, finishing_piece, holds, is_customer, on_calendar, reach, standing, way_patrons,
)
from gotobeds_app.engine import COUNTER_SLOTS
from gotobeds_app.engine.day import ORDER
from gotobeds_app.engine.passing.stood import second_of

from ..violation import WAY_CLOSED, Violation

_UNSETTLED = ("open", "owed", "unmet")
_last: tuple[State, Content, dict[str, Reach | None]] | None = None


def _read(state: State, world: World) -> dict[str, Reach | None]:
    global _last
    if _last is not None and _last[0] is state and _last[1] is world.content:
        return _last[2]
    found = {p: reach(state, world, p, last_chance=False) for p in way_patrons(world)}
    _last = (state, world.content, found)
    return found


def _settled(state: State, after: State, world: World) -> list[str]:
    """Visits that stood unsettled before the command and settled in it, but for ordinary customers: one turned away
    records `"left"`, yet is never on the calendar and never a way's last chance."""
    return [v.id for v in world.content.visits if not is_customer(world, v.id)
            and standing(state, v.id) in _UNSETTLED and standing(after, v.id) not in _UNSETTLED]


def finisher_at_counter(state: State, world: World, patron: str) -> str | None:
    """The beat at the counter when it could finish `patron`'s way now: its finishing piece's `when` names it (or the
    visit that offers it again) and the rest of that `when` already holds."""
    end, beat = finishing_piece(world, patron), counter(state, world)
    if beat is None or end is None or not isinstance(end.learned, When):
        return None
    conditions = end.learned.conditions
    for c in conditions:
        if c.beat is not None and beat in (c.beat, second_of(world, c.beat)) \
                and all(holds(state, world, o) for o in conditions if o is not c):
            return beat
    return None


def check_ways(state: State, after: State, world: World) -> list[Violation]:
    before, now = _read(state, world), _read(after, world)
    found: list[Violation] = []
    settled = _settled(state, after, world)
    unserved = [v for v in settled if standing(after, v) in ("none", "left")]
    for patron, was in before.items():
        is_ = now[patron]
        if was is None or is_ is None:
            continue
        if not was.open and is_.open:
            found.append(Violation(WAY_CLOSED, f"{patron}'s way was shown closed and can be finished again"))
        if not (was.open and is_.open) and (beat := finisher_at_counter(after, world, patron)) is not None:
            found.append(Violation(WAY_CLOSED, f"{patron}'s way was shown closed and {beat}, which could finish it, came"))
        if was.open and not is_.open:
            found += [Violation(WAY_CLOSED, f"{patron}'s way closed through {v}, which was not on the calendar")
                      for v in settled if not on_calendar(state, world, v)]
        if was.open and is_.open and unserved and (shown := reach(state, world, patron)) is not None and shown.risk in unserved:
            found.append(Violation(WAY_CLOSED, f"{patron}'s way stayed open after its last chance {shown.risk} went unserved"))
        if was.open and not was.finished and not is_.finished:
            found += _last_day(state, after, world, patron, is_.open)
    return found


def _time_alone(state: State, after: State, world: World) -> bool:
    """The command moved only the clock: no visit's standing but an ordinary customer's, trust or asking changed, and no
    working was done."""
    def own(s: State) -> tuple[tuple[str, str], ...]:
        return tuple(r for r in s.results if not is_customer(world, r[0]))
    return ((state.ledger, own(state), state.trust, state.asked, state.workings)
            == (after.ledger, own(after), after.trust, after.asked, after.workings))


def _place(state: State) -> tuple[int, int]:
    return state.day, ORDER.index(state.slot)


def _last_day(state: State, after: State, world: World, patron: str, still_open: bool) -> list[Violation]:
    """The last chance's end is the last place that keeps the way open: its day's last slot, or the slot `slot` names.
    Once a slot past it begins with that visit unserved, the way reads closed; and until it, time passing alone never
    closes it. Read only when a slot passes or the way closes, the two cases the check needs."""
    if not (_place(after) > _place(state) and still_open or not still_open and _time_alone(state, after, world)):
        return []
    shown = reach(state, world, patron)
    if shown is None or shown.risk is None or shown.by is None or standing(after, shown.risk) not in _UNSETTLED:
        return []
    served = ORDER.index(shown.slot if shown.slot is not None else COUNTER_SLOTS[-1])
    what = f"day {shown.by}" if shown.slot is None else f"day {shown.by}'s {shown.slot.value}"
    if still_open and _place(after) > (shown.by, served if shown.slot is not None else len(ORDER) - 1):
        return [Violation(WAY_CLOSED, f"{patron}'s way stayed open past {what}, its last chance {shown.risk}'s last "
                                      "slot, with that visit unserved")]
    if not still_open and _place(after) <= (shown.by, served):
        return [Violation(WAY_CLOSED, f"{patron}'s way closed on day {after.day} with time alone, not after {what}, its "
                                      f"last chance {shown.risk}'s last slot")]
    return []
