"""Ending a slot, and what a wait could aim at. `preview_end_slot` is the one place that says what `EndSlot` does:
which beats go and how, what is left unspent, what lapses on the way, whether a chapter skip follows the night
(`skip.py`) and where play lands; `apply` of an `EndSlot` takes its landing slot and day from it and lets the beats go
through the same steps (`counter/visits.py`), so the committed command is the previewed one. `waitable` lists every feast and event a `WaitFor` could name, each with its `preview_wait` or the
engine's refusal."""

from dataclasses import dataclass
from typing import Literal

from .counter import visits
from .calendar import DayFacts
from .day import ORDER, Slot
from .errors import Refused
from .skip import chapter_skip
from .state import State
from .wait import Due, WaitPreview, preview_wait
from .world import World


@dataclass(frozen=True)
class Ahead:
    """A beat still ahead of the player in the current slot, and what letting it go does."""

    beat: str
    """The visit or scene id."""
    kind: Literal["diagnosis", "trade", "scene"]
    """The beat's kind: a visit's own, or `"scene"`."""
    effect: Literal["commission", "leaves", "unseen"]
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
    """The day entered: today; after the night the next day, or the next played day when a chapter skip follows."""
    lapses: tuple[Due, ...]
    """Only after the night: the commissions, the ones `ahead` opens included, that resolve to `"none"` as the next day is
    entered (their `due` is before it), in ledger order. Empty in any other slot."""
    skipped: tuple[DayFacts, ...] = ()
    """The days a chapter skip passes without play, from the day after the night through the day before `arrives`, in
    order; empty when no skip follows (always, outside the night)."""
    skip_line: str | None = None
    """The line id, in the shop's voice, the skip ends on; None when `skipped` is empty."""


@dataclass(frozen=True)
class Waitable:
    id: str
    """The feast or event id: what `WaitFor.target` names."""
    name: str
    """Its display name from the calendar data."""
    kind: Literal["feast", "event"]
    """`"feast"` or `"event"`."""
    preview: WaitPreview | None
    """What `WaitFor(id)` would do, or None when the engine refuses it."""
    refused: str | None
    """The refusal code of `preview_wait` when `preview` is None; None otherwise."""


def _ahead(before: State, world: World, beat: str) -> tuple[Ahead, State]:
    after = visits.go(before, world, beat)
    visit = visits.visit_of(world, beat)
    kind = "scene" if visit is None else ("diagnosis" if visit.kind == "diagnosis" else "trade")
    if len(after.ledger) > len(before.ledger):
        return Ahead(beat, kind, "commission", after.ledger[-1].due), after
    return Ahead(beat, kind, "unseen" if visit is None else "leaves", None), after


def _landing(state: State) -> tuple[Slot, int]:
    """The slot and day `EndSlot` enters: the next slot of the day, the morning of the next day after the night."""
    i = ORDER.index(state.slot)
    return (ORDER[i + 1], state.day) if i + 1 < len(ORDER) else (ORDER[0], state.day + 1)


def preview_end_slot(state: State, world: World) -> EndSlotPreview:
    """What `EndSlot()` would do from `state`; it is never refused. Changes nothing.
    Invariant: `apply(state, EndSlot(), world)` enters `next_slot` of day `arrives.day` with its full hours (none in a
    slot the calendar closes) and no beat behind; each beat of `ahead` has gone as `effect` says, the `Open` entries
    appended to the ledger in order; and exactly the commissions of `lapses` are gone from the ledger, recording
    `"none"` in that order. When `skipped` is not empty the ledger it lands with is empty: a skip never passes open
    work."""
    ahead: list[Ahead] = []
    gone = state
    for beat in visits.beats_ahead(state, world):
        one, gone = _ahead(gone, world, beat)
        ahead.append(one)
    slot, day = _landing(state)
    if day == state.day:
        return EndSlotPreview(tuple(ahead), state.hours_left, slot, world.calendar.facts(day), ())
    lapses = tuple(Due(o.due, "commission", o.visit) for o in visits.lapsing(gone, day))
    skip = chapter_skip(world, state.day, tuple(o for o in gone.ledger if o.due >= day))
    if skip is None:
        return EndSlotPreview(tuple(ahead), state.hours_left, slot, world.calendar.facts(day), lapses)
    return EndSlotPreview(tuple(ahead), state.hours_left, slot, world.calendar.facts(skip.arrives), lapses,
                          tuple(world.calendar.facts(d) for d in skip.days), skip.line)


def waitable(state: State, world: World) -> tuple[Waitable, ...]:
    """Every feast, then every event, in the calendar's data order, each with `preview_wait(state, world, id)` or its
    refusal code (`no_such_day`, `played_day_between`; `unknown_target` cannot happen). Changes nothing. Invariant: an
    entry with a preview is one `apply(state, WaitFor(id), world)` commits, landing on the preview's `arrives.day`; an
    entry without one is one `apply` refuses with `refused`."""
    calendar = world.calendar
    feasts: list[tuple[str, str, Literal["feast", "event"]]] = [(f.id, f.name, "feast") for f in calendar.feasts]
    events: list[tuple[str, str, Literal["feast", "event"]]] = [(e.id, e.name, "event") for e in calendar.events]
    marks = feasts + events
    out: list[Waitable] = []
    for ident, name, kind in marks:
        try:
            out.append(Waitable(ident, name, kind, preview_wait(state, world, ident), None))
        except Refused as refused:
            out.append(Waitable(ident, name, kind, None, refused.reason))
    return tuple(out)
