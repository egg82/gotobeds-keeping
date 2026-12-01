"""A way's shown point of no return comes true (docs/decisions.md, "A way's page shows when it can no longer be
finished"): a way the engine called closed before a command is still closed after it, so it is never finished; and when
the visit it named as the last chance settles unserved, the way is closed from then on."""

from gotobeds_app.engine import State, World, can_finish, reach, standing, way_patrons

from .violation import WAY_CLOSED, Violation


def check_ways(state: State, after: State, world: World) -> list[Violation]:
    found: list[Violation] = []
    for patron in way_patrons(world):
        if can_finish(state, world, patron) is False and can_finish(after, world, patron) is not False:
            found.append(Violation(WAY_CLOSED, f"{patron}'s way was shown closed and can be finished again"))
        shown = reach(state, world, patron)
        risk = None if shown is None else shown.risk
        if risk is not None and standing(after, risk) in ("none", "left") and can_finish(after, world, patron):
            found.append(Violation(WAY_CLOSED, f"{patron}'s way stayed open after its last chance {risk} went unserved"))
    return found
