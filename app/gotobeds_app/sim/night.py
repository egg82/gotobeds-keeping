"""The night's work comes true as listed (docs/decisions/principles.md, "Every shown number comes true"): a `Thread` is
accepted only when `night_work` listed it as open, an `Unthread` only when `release_work` did, a `CallBack` only when
`call_work` did, a `Burn` only when `forget_work` did, and a `Renew` only when `renewals` did; a listed refusal is the
one the engine gives, and an accepted working spends exactly the hours and years the listing showed (for a `Thread`
whose ring holds its side effect, the listing's side price). An accepted
`Unthread` also sleeps through exactly the morning it showed, and an accepted `Burn` blanks the first of the labels it
showed, in order. Once an ending is fixed nothing is listed, and a working is refused as `ENDING_REACHED`.

A working paid in years also leaves exactly the `years_after_next` shown before it, and the `room_after_next` shown on
each one paid so far holds at the prices that followed: that many more kept the years under `YEARS_LIMIT`, and the one
after them took the last years. What an earlier working showed is read again from the workings before it, since every
cost is derived from `State.workings`, with every side effect's year counted (a side effect's own board says what it
costs; an earlier room is held to it once it is paid)."""

from dataclasses import replace

from gotobeds_app.engine import (YEARS_LIMIT, Burn, CallBack, Refused, Renew, State, Thread, Unthread, World, apply,
                                 call_work, forget_work, keepings_paid, night_work, release_work, renewals,
                                 room_after_next, years_after_next, years_more, years_spent)

from .violation import NIGHT_WORK_SHOWN, YEARS_AFTER_SHOWN, Violation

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


def _side_shown(state: State, after: State, command: Working, world: World, years: int) -> int:
    """The years the listing showed for `command`, its side price when the ring it tied holds the side effect."""
    if not isinstance(command, Thread) or years_more(after, world) == years_more(state, world):
        return years
    side = next(w.years_side for w in night_work(state, world) if w.visit == command.visit)
    return -1 if side is None else side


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
    spent, paid = state.hours_left - after.hours_left, years_spent(after, world) - years_spent(state, world)
    years = _side_shown(state, after, command, world, years)
    slept = after.slept[len(state.slept):]
    if (spent, paid, slept) != (hours, years, sleeps):
        return after, [Violation(NIGHT_WORK_SHOWN, f"{key}: {hours}h {years}y {sleeps} shown, {spent}h {paid}y {slept} spent")]
    return after, _blanked(state, after, command, world) + check_years_after(state, after, world)


def _blanked(state: State, after: State, command: Working, world: World) -> list[Violation]:
    """An accepted `Burn` blanks the first of the labels its listing showed, as many as it spent."""
    if not isinstance(command, Burn):
        return []
    shown = next(b.blanks for b in forget_work(state, world) if b.visit == command.visit)
    spent = after.forgotten[len(state.forgotten):]
    if not spent or spent != shown[:len(spent)]:
        return [Violation(NIGHT_WORK_SHOWN, f"{command.visit}: blanks {shown} shown, {spent} spent")]
    return []


def _before_each(state: State) -> list[State]:
    """`state` as it stood before each working paid in years so far, in order."""
    prefixes = [replace(state, workings=state.workings[:i]) for i in range(len(state.workings) + 1)]
    return [b for b, a in zip(prefixes, prefixes[1:]) if keepings_paid(a) > keepings_paid(b)]


def check_years_after(state: State, after: State, world: World) -> list[Violation]:
    """When `after` paid one more working in years than `state`: it leaves the years shown, and every room shown on an
    earlier working says rightly whether this one takes the last years."""
    k = keepings_paid(after)
    if k != keepings_paid(state) + 1:
        return []
    found: list[Violation] = []
    more = years_more(after, world) - years_more(state, world)
    if years_spent(after, world) != (shown := years_after_next(state, world, more)):
        found.append(Violation(YEARS_AFTER_SHOWN, f"working {k}: {shown} years shown after it, {years_spent(after, world)} spent"))
    took_last = years_spent(state, world) < YEARS_LIMIT <= years_spent(after, world)
    for j, before in enumerate(_before_each(state), start=1):
        room = room_after_next(before, world)
        if room is not None and k <= j + room + 1 and took_last != (k == j + room + 1):
            found.append(Violation(YEARS_AFTER_SHOWN, f"working {j} showed room for {room} more, working {k} "
                                                      f"{'took' if took_last else 'did not take'} the last years"))
    return found
