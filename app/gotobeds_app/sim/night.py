"""The night's work comes true as listed (docs/decisions.md, "Every shown number comes true"): a `Thread` is accepted
only when `night_work` listed it as open, a listed refusal is the one the engine gives, and an accepted threading
spends exactly the hours and years the listing showed."""

from gotobeds_app.engine import Refused, State, Thread, World, apply, night_work, years_spent

from .violation import NIGHT_WORK_SHOWN, Violation

BEFORE_THE_RING = frozenset({"no_night_work", "not_night", "slot_closed", "not_enough_hours", "walked_into_marsh"})
"""The refusals `Thread` gives before reading the ring: a listing that shows the work open has promised none of them."""


def attempt_thread(state: State, command: Thread, world: World) -> tuple[State | None, list[Violation]]:
    shown = next((w for w in night_work(state, world) if w.visit == command.visit), None)
    try:
        after = apply(state, command, world)
    except Refused as refused:
        expected = "no_night_work" if shown is None else shown.refused
        if expected != refused.reason and (expected is not None or refused.reason in BEFORE_THE_RING):
            return None, [Violation(NIGHT_WORK_SHOWN, f"{command.visit}: listed {expected}, refused as {refused.reason}")]
        return None, []
    if shown is None or shown.refused is not None:
        return after, [Violation(NIGHT_WORK_SHOWN, f"{command.visit}: listed {shown and shown.refused}, accepted")]
    found: list[Violation] = []
    spent, paid = state.hours_left - after.hours_left, years_spent(after) - years_spent(state)
    if (spent, paid) != (shown.hours, shown.years):
        found.append(Violation(NIGHT_WORK_SHOWN, f"{command.visit}: {shown.hours}h {shown.years}y shown, {spent}h {paid}y spent"))
    return after, found
