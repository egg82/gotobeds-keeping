"""One command attempted, with every invariant its preview carries checked against what the engine then did."""

from gotobeds_app.engine import Command, EndSlot, Refused, State, WaitFor, World, apply, preview_end_slot, waitable

from .dates import check_end_slot_date, check_wait_dates
from .previews import check_end_slot, check_wait
from .violation import END_SLOT_PREVIEW, WAITABLE_LISTING, Violation


def _plain(state: State, command: Command, world: World) -> tuple[State | None, list[Violation]]:
    try:
        return apply(state, command, world), []
    except Refused:
        return None, []


def _end_slot(state: State, world: World) -> tuple[State | None, list[Violation]]:
    preview = preview_end_slot(state, world)
    try:
        after = apply(state, EndSlot(), world)
    except Refused as refused:
        return None, [Violation(END_SLOT_PREVIEW, f"ending the slot is refused as {refused.reason}")]
    return after, check_end_slot(state, after, preview, world) + check_end_slot_date(state, preview, world)


def _wait_for(state: State, command: WaitFor, world: World) -> tuple[State | None, list[Violation]]:
    entry = next((w for w in waitable(state, world) if w.id == command.target), None)
    if entry is None:
        return _plain(state, command, world)
    try:
        after = apply(state, command, world)
    except Refused as refused:
        if entry.preview is None and refused.reason == entry.refused:
            return None, []
        return None, [Violation(WAITABLE_LISTING, f"{command.target}: listed {entry.refused or 'accepted'}, refused as {refused.reason}")]
    if entry.preview is None:
        return after, [Violation(WAITABLE_LISTING, f"{command.target}: listed refused as {entry.refused}, accepted")]
    return after, check_wait(state, after, entry.preview, world) + check_wait_dates(state, entry.preview, world)


def attempt(state: State, command: Command, world: World) -> tuple[State | None, list[Violation]]:
    """The state after `command` (None when the engine refuses it) and the invariants it broke, if any. `EndSlot` and
    `WaitFor` are checked against their previews and, for a wait, the engine's own `waitable` listing."""
    match command:
        case EndSlot():
            return _end_slot(state, world)
        case WaitFor():
            return _wait_for(state, command, world)
        case _:
            return _plain(state, command, world)


