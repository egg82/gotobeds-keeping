"""The supply schedule comes true (docs/decisions.md, "Every shown number comes true"): every certain day the wall
calendar showed holds the same arrivals and visitors when it comes, and work accepted at the counter has its
ingredients offered before it falls due."""

from gotobeds_app.engine import (
    Command, Serve, State, SupplyDay, World, arrivals_on, counter, expected_on, schedule, short_between,
)

from .violation import INGREDIENT_WINDOW, SUPPLY_DATES, Violation


def _goods(day: SupplyDay) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
    return tuple((a.by, a.ref, a.ingredients) for a in day.arrivals)


def check_supply_dates(shown_days: tuple[SupplyDay, ...], after: State, world: World,
                       asked: frozenset[int] = frozenset()) -> list[Violation]:
    """Each certain day shown (`schedule(...).certain` before a command) holds in `after`: the same arrivals and visitors
    on it, or, for a day already passed, the arrivals the world gives it and nothing a forager brings still coming. On a
    day in `asked`, where the command itself asked a forager to bring something, her new basket is not a change."""
    later = {d.day: d for d in schedule(after, world).certain}
    found: list[Violation] = []
    for shown in shown_days:
        now = later.get(shown.day)
        if now is None and shown.day >= after.day:
            found.append(Violation(SUPPLY_DATES, f"day {shown.day} was shown certain and is no longer"))
            continue
        if now is None:
            goods = tuple((a.by, a.ref, a.ingredients) for a in arrivals_on(world, shown.day))
            wanted = tuple(g for g in _goods(shown) if g[0] != "forage")
            if any(c.day == shown.day and not c.arrived for c in after.coming):
                found.append(Violation(SUPPLY_DATES, f"day {shown.day}: what a forager was shown bringing never came"))
        else:
            goods, wanted = _goods(now), _goods(shown)
            if shown.day in asked:
                goods = tuple(g for g in goods if g[0] != "forage" or g in wanted)
        expected = now.expected if now is not None else expected_on(after, world, shown.day)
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
    asked = frozenset(c.day for c in after.coming if c not in before.coming)
    return (check_supply_dates(schedule(before, world).certain, after, world, asked)
            + check_window(before, after, command, world))
