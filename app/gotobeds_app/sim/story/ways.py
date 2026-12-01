"""A way's shown point of no return comes true (docs/decisions.md, "A way's page shows when it can no longer be
finished"): a way the engine called closed before a command is still closed after it, so it is never finished; when
the visit it named as the last chance settles unserved, the way is closed from then on; and a way never closes through
a visit that was not on the calendar the moment before, so "Still open" never turns into "Too late to finish" unseen.

Whether a way can be finished is read once per state: a run's next command starts from the state this one ended in,
so the last answer is kept with the state and content it was read from (a run builds its `World` afresh each step). The last chance itself is read only when a command
settles a visit unserved, the one case its check needs."""

from gotobeds_app.engine import Content, State, World, can_finish, on_calendar, reach, standing, way_patrons

from ..violation import WAY_CLOSED, Violation

_UNSETTLED = ("open", "owed", "unmet")
_last: tuple[State, Content, dict[str, bool | None]] | None = None


def _open(state: State, world: World) -> dict[str, bool | None]:
    global _last
    if _last is not None and _last[0] is state and _last[1] is world.content:
        return _last[2]
    found = {p: can_finish(state, world, p) for p in way_patrons(world)}
    _last = (state, world.content, found)
    return found


def _settled(state: State, after: State, world: World) -> list[str]:
    """Visits that stood unsettled before the command and settled in it."""
    return [v.id for v in world.content.visits
            if standing(state, v.id) in _UNSETTLED and standing(after, v.id) not in _UNSETTLED]


def check_ways(state: State, after: State, world: World) -> list[Violation]:
    before = _open(state, world)
    now = _open(after, world)
    found: list[Violation] = []
    settled = _settled(state, after, world)
    unserved = [v for v in settled if standing(after, v) in ("none", "left")]
    for patron, was in before.items():
        if was is False and now[patron] is not False:
            found.append(Violation(WAY_CLOSED, f"{patron}'s way was shown closed and can be finished again"))
        if was and now[patron] is False:
            found += [Violation(WAY_CLOSED, f"{patron}'s way closed through {v}, which was not on the calendar")
                      for v in settled if not on_calendar(state, world, v)]
        if was and now[patron] and unserved:
            shown = reach(state, world, patron)
            if shown is not None and shown.risk in unserved:
                found.append(Violation(WAY_CLOSED, f"{patron}'s way stayed open after its last chance {shown.risk} went unserved"))
    return found
