"""The night's work comes true as listed (docs/decisions.md, "Every shown number comes true"): a `Thread` is accepted
only when `night_work` listed it as open, an `Unthread` only when `release_work` did, a `CallBack` only when
`call_work` did, a `Burn` only when `forget_work` did, and a `Renew` only when `renewals` did; a listed refusal is the
one the engine gives, and an accepted working spends exactly the hours and years the listing showed. An accepted
`Unthread` also sleeps through exactly the morning it showed, and an accepted `Burn` blanks the first of the labels it
showed, in order. Once an ending is fixed nothing is listed, and a working is refused as `ENDING_REACHED`."""

from gotobeds_app.engine import (Burn, CallBack, Refused, Renew, State, Thread, Unthread, World, apply, call_work,
                                 forget_work, night_work,
                                 release_work, renewals, years_spent)

from .violation import NIGHT_WORK_SHOWN, Violation

BEFORE_THE_RING = frozenset({"no_night_work", "no_renewal", "no_release", "no_calling", "no_forgetting", "not_night",
                             "slot_closed", "not_enough_hours"})
"""The refusals a working gives before reading the ring: a listing that shows the work open has promised none of them."""
ENDING_REACHED = "ending_reached"
"""The refusal of every working once an ending is fixed, when no listing shows any."""

type Working = Thread | Renew | Unthread | CallBack | Burn


def _shown(state: State, command: Working, world: World) -> tuple[str, bool, str | None, int, int, tuple[int, ...]]:
    """What the listing showed for `command`: its key, whether it was listed, its refusal, hours, years and the
    mornings it adds to those slept through."""
    if isinstance(command, Thread):
        w = next((w for w in night_work(state, world) if w.visit == command.visit), None)
        if w is None:
            return command.visit, False, "no_night_work", 0, 0, ()
        return command.visit, True, w.refused, w.hours, w.years, ()
    if isinstance(command, Unthread):
        u = next((u for u in release_work(state, world) if u.visit == command.visit), None)
        if u is None:
            return command.visit, False, "no_release", 0, 0, ()
        return command.visit, True, u.refused, u.hours, 0, (u.sleeps,)
    if isinstance(command, CallBack):
        c = next((c for c in call_work(state, world) if c.visit == command.visit), None)
        if c is None:
            return command.visit, False, "no_calling", 0, 0, ()
        return command.visit, True, c.refused, c.hours, c.years, ()
    if isinstance(command, Burn):
        b = next((b for b in forget_work(state, world) if b.visit == command.visit), None)
        if b is None:
            return command.visit, False, "no_forgetting", 0, 0, ()
        return command.visit, True, b.refused, b.hours, 0, ()
    r = next((r for r in renewals(state, world) if r.ring == command.ring), None)
    if r is None:
        return command.ring, False, "no_renewal", 0, 0, ()
    return command.ring, True, r.refused, r.hours, r.years, ()


def attempt_thread(state: State, command: Working, world: World) -> tuple[State | None, list[Violation]]:
    key, listed, expected, hours, years, sleeps = _shown(state, command, world)
    try:
        after = apply(state, command, world)
    except Refused as refused:
        if not listed and refused.reason == ENDING_REACHED and state.ending is not None:
            return None, []
        if expected != refused.reason and (expected is not None or refused.reason in BEFORE_THE_RING):
            return None, [Violation(NIGHT_WORK_SHOWN, f"{key}: listed {expected}, refused as {refused.reason}")]
        return None, []
    if not listed or expected is not None:
        return after, [Violation(NIGHT_WORK_SHOWN, f"{key}: listed {expected}, accepted")]
    spent, paid = state.hours_left - after.hours_left, years_spent(after) - years_spent(state)
    slept = after.slept[len(state.slept):]
    if (spent, paid, slept) != (hours, years, sleeps):
        return after, [Violation(NIGHT_WORK_SHOWN, f"{key}: {hours}h {years}y {sleeps} shown, {spent}h {paid}y {slept} spent")]
    return after, _blanked(state, after, command, world)


def _blanked(state: State, after: State, command: Working, world: World) -> list[Violation]:
    """An accepted `Burn` blanks the first of the labels its listing showed, as many as it spent."""
    if not isinstance(command, Burn):
        return []
    shown = next(b.blanks for b in forget_work(state, world) if b.visit == command.visit)
    spent = after.forgotten[len(state.forgotten):]
    if not spent or spent != shown[:len(spent)]:
        return [Violation(NIGHT_WORK_SHOWN, f"{command.visit}: blanks {shown} shown, {spent} spent")]
    return []
