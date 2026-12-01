"""Making comes true as shown: an accepted `make` spends exactly the hours its listed recipe showed, and a kept input
leaves the kept stock as it was (docs/decisions.md, "Every shown number comes true" and "Making at the counter turns
stock into a remedy; a kept thing doesn't change")."""

from gotobeds_app.engine import Recipe, State, World, hours_now, stopped

from .violation import MAKE_SHOWN, Violation


def check_make(before: State, after: State, shown: Recipe, world: World) -> list[Violation]:
    """`after` is a committed `Make(shown.id)` from `before`, where `shown` is the recipe as `makeable` listed it."""
    found: list[Violation] = []
    spent = before.hours_left - after.hours_left
    shown_hours = hours_now(before, shown)
    if spent != shown_hours:
        found.append(Violation(MAKE_SHOWN, f"{shown.id}: {shown_hours} hours shown, {spent} spent"))
    kept = {x.id for x in world.content.ingredients if x.kept}
    for item, _ in shown.inputs:
        if item in kept and after.held(item) != before.held(item):
            found.append(Violation(MAKE_SHOWN, f"{shown.id}: kept {item} went from {before.held(item)} to {after.held(item)}"))
    counted = dict(after.made).get(shown.id, 0) - dict(before.made).get(shown.id, 0)
    if counted != (0 if stopped(world, shown) else 1):
        found.append(Violation(MAKE_SHOWN, f"{shown.id}: made count rose by {counted}"))
    if hours_now(after, shown) > shown_hours:
        found.append(Violation(MAKE_SHOWN, f"{shown.id}: hours rose from {shown_hours} to {hours_now(after, shown)}"))
    made = after.held(shown.makes) - before.held(shown.makes)
    if made != (0 if stopped(world, shown) else 1):
        found.append(Violation(MAKE_SHOWN, f"{shown.id}: {made} {shown.makes} made"))
    return found
