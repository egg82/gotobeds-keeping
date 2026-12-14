"""No deadline leaves the player no slot to act in (docs/decisions/days.md, "A deadline falls where the player can
act"): a commission new on the ledger has an open acting slot from the slot it was taken through its due day, and a ring
newly hung or renewed has an open night in its slack window. Read from the engine's own dates and its own shut slots
(the calendar's closings and the mornings a releasing sleeps through), so an `after` placement, a renewal or a slept
morning is checked as it lands; the content loader refuses the same placement before play
(`content/deadline_checks.py`), where only the calendar's closings are known.

The Assessor's sealed nights are the player's doing (design ruling on #92): work they shut out is missed and counted in
the readout, never a failure, except that the shop must never take on night work the seal leaves no night for
(`SEALED_WORK_TAKEN`).

A calling back never falls due with what its bottle needs out of reach (design ruling on #99: the sundew's refusal must
never become a softlock). When a commission is newly owed a calling back, every stock ingredient that every winning
bottle of its case uses up must be held, coming by its due day, or able to be brought in by then: a sourcing that brings
it comes on some day from today on (a forager's while a visit by them is placed that day, an event's on a day its event
holds, the herb bed's any afternoon), early enough to arrive by the due day (`CALLING_STOCK`). It is a bound: what a
forager wants in return is taken as met here (the acceptance fork pays it: `CALLING_WANTS` in `CHECKED_NIGHTLY`, `guarantee/`), and a placed visit's `when` is not
followed, so a gated forager counts as coming."""

from functools import cache

from gotobeds_app.content.callings import BottleCalling
from gotobeds_app.content.deadline_checks import acting_slots, can_act, ring_window
from gotobeds_app.engine import Open, Slot, Sourcing, State, World, counter, due_of, is_offer, is_shut
from gotobeds_app.minigames import bottle

from .violation import CALLING_STOCK, CHECKED_NIGHTLY, DEADLINE_CLOSED, OFFER_IMPOSSIBLE, SEALED_WORK_TAKEN, Violation


def _night_work(o: Open) -> bool:
    return o.at_night


def check_deadlines(state: State, after: State, world: World) -> list[Violation]:
    """What `after` newly pins that `state` did not: a ledger entry or newly owed night work, or a ring hung or renewed
    (new, or its `due` changed)."""
    found: list[Violation] = []

    def unsealed(day: int, slot: Slot) -> bool:
        return world.calendar.is_closed(day, slot) or after.asleep(day, slot)

    def shut(day: int, slot: Slot) -> bool:
        return is_shut(after, world, day, slot)
    visits = {v.id: v for v in world.content.visits}
    known = {o.visit for o in state.ledger}
    owed = {o.visit for o in state.ledger if _night_work(o)}
    start = (after.day, after.slot)
    for o in after.ledger:
        if o.visit in visits and o.visit not in known and not can_act(
                world.calendar, start, o.due, acting_slots(visits[o.visit], world.content), unsealed):
            found.append(Violation(DEADLINE_CLOSED, f"{o.visit} falls due on day {o.due} with no open slot to act in"))
        elif _night_work(o) and o.visit not in owed and not can_act(world.calendar, start, o.due, (Slot.NIGHT,), shut):
            found.append(Violation(SEALED_WORK_TAKEN, f"{o.visit} owes night work due day {o.due} with every night sealed"))
    before = {h.ring: h.due for h in state.wall}
    for h in after.wall:
        if h.due is not None and before.get(h.ring) != h.due and not can_act(world.calendar, *ring_window(h.due, _slack(world, h.ring)), (Slot.NIGHT,), unsealed):
            found.append(Violation(DEADLINE_CLOSED, f"ring {h.ring} has no open night from day {h.due} through its slack"))
    return found


def _slack(world: World, ring_id: str) -> int | None:
    return next(r.slack for r in world.content.rings if r.id == ring_id)


def check_offer(state: State, after: State, world: World) -> list[Violation]:
    """An offer newly at the counter that, taken alone, could not be finished by its due day: no open slot its work
    needs, counting the calendar's closings and slept mornings but not the seal, which is the player's doing."""
    beat = counter(after, world)
    if beat is None or beat == counter(state, world) or not is_offer(world, beat):
        return []
    visit = next(v for v in world.content.visits if v.id == beat)
    due = due_of(after, world, visit)
    if can_act(world.calendar, (after.day, after.slot), due, acting_slots(visit, world.content),
               lambda d, s: world.calendar.is_closed(d, s) or after.asleep(d, s)):
        return []
    return [Violation(OFFER_IMPOSSIBLE, f"{beat}: its work cannot be done by day {due}")]


CALLING_WANTS = "calling_stock_wants"
CHECKED_NIGHTLY[CALLING_WANTS] = "a forager's price for a calling back's ingredient: the acceptance fork (--reach, the seeded sweep)"


@cache
def needs(case: bottle.Case) -> tuple[str, ...]:
    """The stock ingredients every winning bottle of `case` uses up, in item order."""
    won = [set(bottle.seal(case, bottle.Plan(w)).uses) for w in bottle.winners(case)]
    return tuple(i.ingredient for i in case.items if i.ingredient is not None and won and all(i.ingredient in u for u in won))


def calling_needs(world: World, calling: str) -> tuple[str, ...]:
    c = world.callings.get(calling)
    return needs(c.case) if isinstance(c, BottleCalling) else ()


def work_needs(world: World, entry: Open) -> tuple[str, ...]:
    """The stock night work owed on `entry` uses up whatever its plan, one per unit: a calling back's bottle stock, or the
    herb-bed plants an owed forgetting's bundle binds."""
    if entry.calls is not None:
        return calling_needs(world, entry.calls)
    return () if entry.forgets is None else world.forgettings[entry.forgets].binds


def _comes_on(world: World, sourcing: Sourcing, day: int) -> bool:
    kind, ref = sourcing.supply.kind, sourcing.supply.ref
    if kind == "herb_bed":
        return True
    if kind == "event":
        return any(m.id == ref for m in world.calendar.facts(day).events)
    villagers = {v.id: v.villager for v in world.content.visits}
    placed = (b for d in world.content.days.played if d.day == day for beats in d.beats.values() for b in beats)
    return any(villagers.get(b) == ref for b in placed)


def _reachable(state: State, world: World, item: str, due: int) -> bool:
    if state.held(item) > 0:
        return True
    by_id = {s.id: s for s in world.content.sourcing}
    if any(c.day <= due and item in dict(by_id[c.sourcing].brings) for c in state.coming):
        return True
    return any(item in dict(s.brings) and any(_comes_on(world, s, d) for d in range(state.day, due - s.arrives_in_days + 1))
               for s in world.content.sourcing)


def check_calling_stock(state: State, after: State, world: World) -> list[Violation]:
    known = {o.visit for o in state.ledger if o.calls is not None}
    return [Violation(CALLING_STOCK, f"{o.visit}: {item} cannot reach stock by day {o.due}")
            for o in after.ledger if o.calls is not None and o.visit not in known
            for item in calling_needs(world, o.calls) if not _reachable(after, world, item, o.due)]
