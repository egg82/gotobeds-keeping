"""The night's work comes true as listed (docs/decisions.md, "Every shown number comes true"): a `Thread` is accepted
only when `night_work` listed it as open, and a `Renew` only when `renewals` did; a listed refusal is the one the engine
gives, and an accepted working spends exactly the hours and years the listing showed."""

from gotobeds_app.engine import Refused, Renew, State, Thread, World, apply, night_work, renewals, years_spent

from .violation import NIGHT_WORK_SHOWN, Violation

BEFORE_THE_RING = frozenset({"no_night_work", "no_renewal", "not_night", "slot_closed", "not_enough_hours",
                             "walked_into_marsh"})
"""The refusals a working gives before reading the ring: a listing that shows the work open has promised none of them."""


def _shown(state: State, command: Thread | Renew, world: World) -> tuple[str, bool, str | None, int, int]:
    """What the listing showed for `command`: its key, whether it was listed, its refusal, hours and years."""
    if isinstance(command, Thread):
        w = next((w for w in night_work(state, world) if w.visit == command.visit), None)
        if w is None:
            return command.visit, False, "no_night_work", 0, 0
        return command.visit, True, w.refused, w.hours, w.years
    r = next((r for r in renewals(state, world) if r.ring == command.ring), None)
    if r is None:
        return command.ring, False, "no_renewal", 0, 0
    return command.ring, True, r.refused, r.hours, r.years


def attempt_thread(state: State, command: Thread | Renew, world: World) -> tuple[State | None, list[Violation]]:
    key, listed, expected, hours, years = _shown(state, command, world)
    try:
        after = apply(state, command, world)
    except Refused as refused:
        if expected != refused.reason and (expected is not None or refused.reason in BEFORE_THE_RING):
            return None, [Violation(NIGHT_WORK_SHOWN, f"{key}: listed {expected}, refused as {refused.reason}")]
        return None, []
    if not listed or expected is not None:
        return after, [Violation(NIGHT_WORK_SHOWN, f"{key}: listed {expected}, accepted")]
    spent, paid = state.hours_left - after.hours_left, years_spent(after) - years_spent(state)
    if (spent, paid) != (hours, years):
        return after, [Violation(NIGHT_WORK_SHOWN, f"{key}: {hours}h {years}y shown, {spent}h {paid}y spent")]
    return after, []
