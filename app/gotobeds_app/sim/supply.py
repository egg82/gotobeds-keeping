"""The supply schedule comes true (docs/decisions/principles.md, "Every shown number comes true"): every certain day the
wall calendar showed holds the same arrivals and visitors when it comes, joined only by a forager's basket the command
itself ordered for it, and work accepted at the counter has its ingredients offered before it falls due. The working
that pays the last years takes the days from the walk on, as its price says, so a day shown before the walk was set is
not held to what it showed once the walk takes it; once a shown day carries the walk, every day is held again."""

from gotobeds_app.engine import (
    Coming, Command, Serve, Source, State, SupplyDay, World, arrivals_for, coming_on, counter, expected_on, schedule,
    short_between, walk_day,
)
from gotobeds_app.engine.state import replace

from .violation import INGREDIENT_WINDOW, SUPPLY_DATES, Violation


def _goods(day: SupplyDay) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
    return tuple((a.by, a.ref, a.ingredients) for a in day.arrivals)


def _ordered(before: State, command: Command, world: World) -> tuple[Coming, ...]:
    """The basket `command` asks a forager for: a `Source` whose sourcing brings later puts one `Coming` on the day its
    offer shows (checked in `sourcing.py`); no other command orders anything."""
    if not isinstance(command, Source):
        return ()
    sourcing = next((s for s in world.content.sourcing if s.id == command.sourcing), None)
    if sourcing is None or sourcing.arrives_in_days == 0:
        return ()
    return (Coming(before.day + sourcing.arrives_in_days, sourcing.id),)


def check_supply_dates(shown_days: tuple[SupplyDay, ...], after: State, world: World,
                       ordered: tuple[Coming, ...] = ()) -> list[Violation]:
    """Each certain day shown (`schedule(...).certain` before a command) holds in `after`: the same arrivals and
    visitors on it, after them only what `ordered` brings that day, or, for a day already passed, the arrivals the world
    gives it (nothing from the walk on) and nothing a forager brings still coming."""
    later = {d.day: d for d in schedule(after, world).certain}
    walked = walk_day(after, world)
    walk = None if any(d.walk for d in shown_days) else walked
    found: list[Violation] = []
    for shown in shown_days:
        if walk is not None and shown.day >= walk:
            continue
        gone = walked is not None and shown.day >= walked
        now = later.get(shown.day)
        if now is None and shown.day >= after.day:
            found.append(Violation(SUPPLY_DATES, f"day {shown.day} was shown certain and is no longer"))
            continue
        if now is None:
            goods = () if gone else tuple((a.by, a.ref, a.ingredients) for a in arrivals_for(after, world, shown.day))
            wanted = tuple(g for g in _goods(shown) if g[0] != "forage")
            if any(c.day == shown.day and not c.arrived for c in after.coming):
                found.append(Violation(SUPPLY_DATES, f"day {shown.day}: what a forager was shown bringing never came"))
        else:
            asked = coming_on(replace(after, coming=ordered), world, shown.day)
            goods, wanted = _goods(now), _goods(shown) + tuple((a.by, a.ref, a.ingredients) for a in asked)
        expected = now.expected if now is not None else () if gone else expected_on(after, world, shown.day)
        if goods != wanted or expected != shown.expected:
            found.append(Violation(SUPPLY_DATES, f"day {shown.day}: what was shown certain is not what came"))
    return found


def check_window(before: State, after: State, command: Command, world: World) -> list[Violation]:
    """A `Serve` made at the counter that leaves the visit owed a remedy has every input of its recipe offered from
    today through the due day."""
    if not isinstance(command, Serve) or counter(before, world) != command.visit:
        return []
    entry = next((o for o in after.ledger if o.visit == command.visit and o.owes is not None), None)
    if entry is None or entry.owes is None:
        return []
    short = short_between(world, entry.owes, after.day, entry.due)
    if not short:
        return []
    return [Violation(INGREDIENT_WINDOW, f"{entry.visit}: {len(short)} inputs of {entry.owes} not offered by day {entry.due}")]


def check_supply(before: State, after: State, command: Command, world: World) -> list[Violation]:
    """`after` is `command` accepted from `before`."""
    shown = schedule(before, world).certain
    ordered = _ordered(before, command, world)
    return check_supply_dates(shown, after, world, ordered) + check_window(before, after, command, world)
