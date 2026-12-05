"""The Saltcote count comes true (docs/decisions/marsh.md, "Cobb counts the Saltcote children"): from the count day on,
the count the page shows never changes; and once the day of a child's walk home has passed, the child is counted
standing exactly when the scene that shows it walking home never came, unless that day came after an ending was fixed,
when only the ending's own scenes come (`endings/after.py`)."""

from gotobeds_app.engine import State, World, children_standing, saltcote_counted, standing

from .endings import fixed_day

from ..violation import SALTCOTE_COUNT, Violation


def check_count(state: State, after: State, world: World) -> list[Violation]:
    law = world.content.saltcote
    if law is None:
        return []
    found: list[Violation] = []
    was, now = saltcote_counted(state, world), saltcote_counted(after, world)
    if was is not None and was != now:
        found.append(Violation(SALTCOTE_COUNT, f"the count moved from {was} to {now} after the count day"))
    if after.day == state.day:
        return found
    placed = {b: d.day for d in world.content.days.played for beats in d.beats.values() for b in beats}
    stands, fixed = children_standing(after, world), fixed_day(after, world)
    for child in law.children:
        day = placed.get(child.home or "")
        if day is None or not state.day <= day < after.day or (fixed is not None and day > fixed):
            continue
        walked = standing(after, child.home or "") == "seen"
        if walked == (child.id in stands):
            found.append(Violation(SALTCOTE_COUNT, f"{child.id} counted {'standing' if walked else 'gone'} but its walk home "
                                                   f"{'came' if walked else 'never came'}"))
    return found
