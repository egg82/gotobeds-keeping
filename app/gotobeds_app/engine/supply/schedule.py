"""The supply calendar's schedule (docs/systems/engine.md, "Supply calendar"; docs/decisions/principles.md, "Every shown number
comes true"): what reaches the shop on each day and who is expected, worked out from the calendar and the content, never
rolled.

- `arrivals_on(world, day)`: what comes to the shop on `day`. First each calendar event that holds that day and that
  some ingredient names as an `event` supply, with those ingredients in content order (events in calendar order), only
  the goods its sourcings bring that day, the day's lots where content rotates the event's lots (`lots.py`) and only
  what is in season (`comes.py`, `brings_on`); then
  each trade visit with no `when` placed on that day, with its `offers`, in slot then beat order. A pure function of the
  world and the day, so a date once shown holds whatever the player does.
- `arrivals_for(state, world, day)`: `arrivals_on`, with each trade visit placed that day whose `when` holds in `state`
  in its place in slot then beat order, and none of Bryony's routes once her walks have stopped (`comes.py`,
  `walks_closed`). Decided on a certain day for the reason `expected_on` is.
- `coming_on(state, world, day)`: what sourcings the player asked for bring on `day` (`State.coming`, in the order
  asked), each by its forager (`"forage"`, `ref` the villager). Fixed once asked, so a date once shown holds.
- `offered(world, ingredient, day)`: the ingredient grows in the herb bed (always to hand) or arrives on `day`
  (`arrivals_on`: a gated trade visitor's goods never count).
- `expected_on(state, world, day)`: the villager of each visit placed on `day` whose `when` holds in `state`, in slot
  then beat order, each once; an `unannounced` visit is never listed. Checked content lets any other visit's `when` name
  only results, and places it at least `CERTAIN_DAYS` after its beat can last be open (`content/when_checks.py`), so on
  a certain day it is already decided.
- `schedule(state, world)`: the week from today. `certain` is today and the `CERTAIN_DAYS` after it, each with its
  arrivals (`arrivals_for`, then `coming_on`) and who is expected; an arrival's `wanted_by` lists the owed commissions on the ledger, due that day or
  later, whose remedy's recipe takes one of its ingredients. `rumoured` is the days after those up to `WEEK_DAYS` from
  today (none once the walk is set: every day of the week is then certain), each with the ids of the rumours content places on it (data order) and who is expected. A rumoured day never
  carries arrivals: past the certain days nothing is promised. A rumour stays on its day once the day turns certain (the
  certain day's `rumours`), until the day is today. Once the last years are paid (`standing/costs.py`,
  `walk_day`), the whole week is certain, and the walk's day and every day after it show nothing, since nothing else comes once the shopkeeper walks
  into the marsh, and the walk's day is marked `walk`: it is always a certain day, the dawn after the working's night.
- `short_between(world, remedy, first, last)`: the inputs of the first recipe (content order) that makes `remedy` which
  are offered on no day from `first` through `last`; empty when none is short or no recipe makes it. Checked content
  leaves nothing short for work accepted at the counter, from the visit's played day through its due day
  (`content/supply_checks.py`), and the simulator checks that on every such serve."""

from dataclasses import dataclass

from ..content import Recipe, Visit
from ..passing.beat_state import holds
from ..passing.kept import Kept
from ..standing.costs import walk_day
from ..state import Open, State
from ..world import World
from .comes import brings_on, walks_closed
from .lots import on_cart

CERTAIN_DAYS = 2
"""Days after today whose supply is shown for certain."""
WEEK_DAYS = 7
"""Days the schedule covers, today included."""


@dataclass(frozen=True)
class Arrival:
    by: str
    """`"event"` (a calendar event, `ref` its id), `"visit"` (a trade visit placed that day, `ref` its id) or
    `"forage"` (what the player asked a forager for, `ref` the forager's villager id)."""
    ref: str
    ingredients: tuple[str, ...]
    wanted_by: tuple[str, ...] = ()
    """Visit ids of owed commissions this arrival can supply; set only by `schedule`."""


@dataclass(frozen=True)
class SupplyDay:
    day: int
    arrivals: tuple[Arrival, ...]
    expected: tuple[str, ...]
    """Villager ids."""
    walk: bool = False
    """The shopkeeper walks into the marsh at this day's dawn."""
    rumours: tuple[str, ...] = ()
    """Rumour ids content placed on the day, kept once it turns certain, until it is today (data order)."""


@dataclass(frozen=True)
class RumourDay:
    day: int
    rumours: tuple[str, ...]
    """Rumour ids."""
    expected: tuple[str, ...]
    """Villager ids."""


@dataclass(frozen=True)
class Schedule:
    certain: tuple[SupplyDay, ...]
    rumoured: tuple[RumourDay, ...]


def _placed(world: World, day: int) -> tuple[str, ...]:
    played = next((d for d in world.content.days.played if d.day == day), None)
    return () if played is None else tuple(b for beats in played.beats.values() for b in beats)


def _carted(world: World, event: str, day: int, state: State | None) -> frozenset[str] | None:
    """The goods the event's sourcings bring on `day`: its lots that day (`lots.py`), each with what it brings in season
    (`comes.py`, `brings_on`), none of a route once `state`'s walks have stopped; None when no sourcing comes with the event."""
    by_id = {s.id: s for s in world.content.sourcing if s.supply.kind == "event" and s.supply.ref == event}
    if not by_id:
        return None
    return frozenset(x for lot in on_cart(world, event, day) if lot in by_id
                     and not (state is not None and walks_closed(state, world, by_id[lot])) for x, _ in brings_on(world, by_id[lot], day))


def arrivals_on(world: World, day: int) -> tuple[Arrival, ...]:
    return _arrivals(world, day, None)


def arrivals_for(state: State, world: World, day: int) -> tuple[Arrival, ...]:
    return _arrivals(world, day, state)


def _arrivals(world: World, day: int, state: State | None) -> tuple[Arrival, ...]:
    held = {m.id for m in world.calendar.facts(day).events}
    out: list[Arrival] = []
    for event in world.calendar.events:
        if event.id in held:
            carted = _carted(world, event.id, day, state)
            brings = tuple(i.id for i in world.content.ingredients
                           if any(s.kind == "event" and s.ref == event.id for s in i.supplies) and (carted is None or i.id in carted))
            if brings:
                out.append(Arrival("event", event.id, brings))
    visits = {v.id: v for v in world.content.visits}
    for beat in _placed(world, day):
        visit = visits.get(beat)
        if visit is None or visit.kind != "trade" or not visit.offers:
            continue
        if visit.when is None or (state is not None and holds(state, world, visit.when)):
            out.append(Arrival("visit", visit.id, visit.offers))
    return tuple(out)


def coming_on(state: State, world: World, day: int) -> tuple[Arrival, ...]:
    sourcing = {s.id: s for s in world.content.sourcing}
    return tuple(Arrival(sourcing[c.sourcing].supply.kind, sourcing[c.sourcing].supply.ref or "",
                         tuple(x for x, _ in sourcing[c.sourcing].brings))
                 for c in state.coming if c.day == day)


def offered(world: World, ingredient: str, day: int) -> bool:
    item = next((i for i in world.content.ingredients if i.id == ingredient), None)
    if item is not None and any(s.kind == "herb_bed" for s in item.supplies):
        return True
    return any(ingredient in a.ingredients for a in arrivals_on(world, day))


def placed_on(state: State, world: World, day: int) -> tuple[Visit, ...]:
    """The visits placed on `day` whose `when` holds in `state`, in slot then beat order."""
    visits = {v.id: v for v in world.content.visits}
    return tuple(visits[b] for b in _placed(world, day) if b in visits and holds(state, world, visits[b].when))


def expected_on(state: State, world: World, day: int) -> tuple[str, ...]:
    visits = {v.id: v for v in world.content.visits}
    who = [visits[b].villager for b in _placed(world, day)
           if b in visits and not visits[b].unannounced and holds(state, world, visits[b].when)]
    return tuple(dict.fromkeys(who))


def recipe_for(world: World, remedy: str) -> Recipe | None:
    """The first recipe, in content order, that makes `remedy`."""
    return next((r for r in world.content.recipes if r.makes == remedy), None)


def _wants(world: World, entry: Open) -> frozenset[str]:
    recipe = recipe_for(world, entry.owes) if entry.owes is not None else None
    return frozenset() if recipe is None else frozenset(x for x, _ in recipe.inputs)


def _supply_day(state: State, world: World, day: int) -> SupplyDay:
    walk = walk_day(state, world)
    if walk is not None and day >= walk:
        return SupplyDay(day, (), (), walk=day == walk)
    owed = [(o, _wants(world, o)) for o in state.ledger if o.owes is not None and o.due >= day]
    arrivals = tuple(Arrival(a.by, a.ref, a.ingredients, tuple(o.visit for o, wants in owed if wants & set(a.ingredients)))
                     for a in (*arrivals_for(state, world, day), *coming_on(state, world, day)))
    rumours = tuple(r.id for r in world.content.rumours if r.day == day and day > state.day)
    return SupplyDay(day, arrivals, expected_on(state, world, day), rumours=rumours)


_scheduled = Kept[None, Schedule]()


def schedule(state: State, world: World) -> Schedule:
    """The wall calendar from `state`, kept per state: a command's check reads the one after it, and the next command's
    reads it again as the one before."""
    kept = _scheduled.of(state, world)
    if None not in kept:
        kept[None] = _schedule(state, world)
    return kept[None]


def _schedule(state: State, world: World) -> Schedule:
    today, walk = state.day, walk_day(state, world)
    certain_to = today + (WEEK_DAYS if walk is not None else CERTAIN_DAYS + 1)
    certain = tuple(_supply_day(state, world, d) for d in range(today, certain_to))
    rumoured = tuple(RumourDay(d, tuple(r.id for r in world.content.rumours if r.day == d), expected_on(state, world, d))
                     for d in range(certain_to, today + WEEK_DAYS))
    return Schedule(certain, rumoured)


def short_between(world: World, remedy: str, first: int, last: int) -> tuple[str, ...]:
    recipe = recipe_for(world, remedy)
    if recipe is None:
        return ()
    return tuple(x for x, _ in recipe.inputs if not any(offered(world, x, d) for d in range(first, last + 1)))
