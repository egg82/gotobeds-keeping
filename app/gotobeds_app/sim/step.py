"""One command attempted, with every invariant its preview carries checked against what the engine then did."""

from gotobeds_app.engine import (
    Burn, CallBack, Command, EndSlot, Make, Refused, Renew, Source, State, Thread, Unthread, WaitFor, World, apply, makeable, preview_end_slot,
    waitable,
)

from .players.applied import applied
from .dates import check_end_slot_date, check_wait_dates
from .deadlines import check_calling_stock, check_deadlines, check_offer
from .landing import check_landing, check_wait_usable
from .making import check_make
from .night import attempt_thread
from .previews import check_end_slot, check_wait
from .story.saltcote import check_count
from .skip import check_skip
from .story.week_cap import check_pass
from .sourcing import attempt_source
from .supply import check_supply
from .story.ways import check_ways
from .story.endings import check_ending
from .violation import END_SLOT_PREVIEW, MAKE_SHOWN, WAITABLE_LISTING, Violation


def plain(state: State, command: Command, world: World) -> tuple[State | None, list[Violation]]:
    try:
        return applied(state, command, world), []
    except Refused:
        return None, []


def _end_slot(state: State, world: World) -> tuple[State | None, list[Violation]]:
    preview = preview_end_slot(state, world)
    try:
        after = apply(state, EndSlot(), world)
    except Refused as refused:
        return None, [Violation(END_SLOT_PREVIEW, f"ending the slot is refused as {refused.reason}")]
    found = check_end_slot(state, after, preview, world) + check_end_slot_date(state, preview, world)
    return after, found + check_skip(state, after, preview, world) + check_landing(after, world)


def _wait_for(state: State, command: WaitFor, world: World) -> tuple[State | None, list[Violation]]:
    entry = next((w for w in waitable(state, world) if w.id == command.target), None)
    if entry is None:
        return plain(state, command, world)
    try:
        after = apply(state, command, world)
    except Refused as refused:
        if entry.preview is None and refused.reason == entry.refused:
            return None, []
        return None, [Violation(WAITABLE_LISTING, f"{command.target}: listed {entry.refused or 'accepted'}, refused as {refused.reason}")]
    if entry.preview is None:
        return after, [Violation(WAITABLE_LISTING, f"{command.target}: listed refused as {entry.refused}, accepted")]
    found = check_wait(state, after, entry.preview, world) + check_wait_dates(state, entry.preview, world)
    return after, found + check_landing(after, world) + check_wait_usable(after, command.target, world)


def _make(state: State, command: Make, world: World) -> tuple[State | None, list[Violation]]:
    shown = next((r for r in makeable(state, world) if r.id == command.recipe), None)
    try:
        after = apply(state, command, world)
    except Refused as refused:
        return None, [] if shown is None else [Violation(MAKE_SHOWN, f"{command.recipe}: listed, refused as {refused.reason}")]
    if shown is None:
        return after, [Violation(MAKE_SHOWN, f"{command.recipe}: not listed, accepted")]
    return after, check_make(state, after, shown, world, command.aside)


def attempt(state: State, command: Command, world: World) -> tuple[State | None, list[Violation]]:
    """The state after `command` (None when the engine refuses it) and the invariants it broke, if any. `EndSlot` and
    `WaitFor` are checked against their previews and, for a wait, the engine's own `waitable` listing; `Make` against
    the recipe `makeable` listed; a `Thread`, `Unthread`, `CallBack`, `Burn` or `Renew` against what `night_work`,
    `release_work`, `call_work`, `forget_work` or `renewals` listed; a `Source`
    against what `offers` listed (`sourcing.py`); an `EndSlot` that skips days
    against the skip's rules too, and both land where something is offered (`landing.py`). Every accepted command is checked against the supply schedule shown before
    it (`supply.py`), for no more than a week passed before Martinmas (`story/week_cap.py`), for no new commission or ring left with no open slot its work needs (`deadlines.py`), and for a
    way's shown point of no return coming true (`story/ways.py`), for the Saltcote count coming true
    (`story/saltcote.py`), for the ending reached staying true to its rule (`story/endings.py`), for a calling back owed
    with its sundew out of reach, and for an offer at the counter that could not be finished by its due day if taken
    alone (`deadlines.py`)."""
    after, found = _checked(state, command, world)
    if after is None:
        return after, found
    found += check_supply(state, after, command, world) + check_deadlines(state, after, world) + check_pass(state, after, world)
    return (after, found + check_ways(state, after, world) + check_count(state, after, world)
            + check_calling_stock(state, after, world) + check_offer(state, after, world) + check_ending(state, after, world))


def _checked(state: State, command: Command, world: World) -> tuple[State | None, list[Violation]]:
    match command:
        case EndSlot():
            return _end_slot(state, world)
        case WaitFor():
            return _wait_for(state, command, world)
        case Make():
            return _make(state, command, world)
        case Thread() | Renew() | Unthread() | CallBack() | Burn():
            return attempt_thread(state, command, world)
        case Source():
            return attempt_source(state, command, world)
        case _:
            return plain(state, command, world)


