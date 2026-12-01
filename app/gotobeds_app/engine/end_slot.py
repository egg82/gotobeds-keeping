"""Ending a slot, and what a wait could aim at. `preview_end_slot` is the one place that says what `EndSlot` does:
which beats go and how, what is left unspent, where play lands and what lapses on the way; `apply` of an `EndSlot` takes
its landing slot and day from it and lets the beats go through the same steps (`visits.py`), so the committed command is
the previewed one. `waitable` lists every feast and event a `WaitFor` could name, each with its `preview_wait` or the
engine's refusal."""

from dataclasses import dataclass

from .calendar import DayFacts
from .day import Slot
from .state import State
from .wait import Due, WaitPreview
from .world import World


@dataclass(frozen=True)
class Ahead:
    """A beat still ahead of the player in the current slot, and what letting it go does."""

    beat: str
    """The visit or scene id."""
    kind: str
    """`"diagnosis"`, `"trade"` or `"scene"`."""
    effect: str
    """`"commission"` (a diagnosis visit with a deadline: it goes onto the ledger, `due` set), `"leaves"` (a visit with
    nothing to open: the villager goes, result `"left"`) or `"unseen"` (a scene goes unseen, result `"seen"`)."""
    due: int | None
    """The last day the commission may be served; None unless `effect` is `"commission"`."""


@dataclass(frozen=True)
class EndSlotPreview:
    ahead: tuple[Ahead, ...]
    """Every beat still ahead in this slot, in the order they go; empty when the counter is empty."""
    hours_unspent: int
    """The hours left in the slot that go unspent: `state.hours_left` (0 in a closed slot)."""
    next_slot: Slot
    """The slot entered: the next in order, the morning after the night."""
    arrives: DayFacts
    """The day entered: today, or the next day after the night."""
    lapses: tuple[Due, ...]
    """Only after the night: the commissions, the ones `ahead` opens included, that resolve to `"none"` as the next day is
    entered (their `due` is before it), in ledger order. Empty in any other slot."""


@dataclass(frozen=True)
class Waitable:
    id: str
    """The feast or event id: what `WaitFor.target` names."""
    name: str
    """Its display name from the calendar data."""
    kind: str
    """`"feast"` or `"event"`."""
    preview: WaitPreview | None
    """What `WaitFor(id)` would do, or None when the engine refuses it."""
    refused: str | None
    """The refusal code of `preview_wait` when `preview` is None; None otherwise."""


def preview_end_slot(state: State, world: World) -> EndSlotPreview:
    """What `EndSlot()` would do from `state`; it is never refused. Changes nothing.
    Invariant: `apply(state, EndSlot(), world)` enters `next_slot` of day `arrives.day` with its full hours (none in a
    slot the calendar closes) and no beat behind; each beat of `ahead` has gone as `effect` says, the `Open` entries
    appended to the ledger in order; and exactly the commissions of `lapses` are gone from the ledger, recording
    `"none"` in that order."""
    raise NotImplementedError


def waitable(state: State, world: World) -> tuple[Waitable, ...]:
    """Every feast, then every event, in the calendar's data order, each with `preview_wait(state, world, id)` or its
    refusal code (`no_such_day`, `played_day_between`; `unknown_target` cannot happen). Changes nothing. Invariant: an
    entry with a preview is one `apply(state, WaitFor(id), world)` commits, landing on the preview's `arrives.day`; an
    entry without one is one `apply` refuses with `refused`."""
    raise NotImplementedError
