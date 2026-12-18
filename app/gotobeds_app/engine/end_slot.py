"""Ending a slot, and what a wait could aim at. `run_end_slot` is the one place that says what `EndSlot` does: which
beats go and how, which wants holding the slot it walks past for good (`counter/wants.py`, `walk_past`), what
is left unspent, what lapses on the way, whether a skip follows a night (`skip.py`), which empty
slots then pass on their own (`passing/empty.py`) and where play lands; `preview_end_slot` is its preview and `apply`
of an `EndSlot` commits its state, so the committed command is the previewed one. `waitable` lists every feast and event a `WaitFor` could name, each with its `preview_wait` or the
engine's refusal."""

from dataclasses import dataclass
from typing import Literal

from .back_room.call import staying, stays_until
from .back_room.wall import giving_way
from .counter import let_go, visits
from .counter.lapsing.pool_echo import pool_scenes
from .calendar import DayFacts
from .day import ORDER, Slot
from .errors import Refused
from .endings.after import frozen
from .marsh.figure import passed
from .passing.dawn import dawn
from .counter.wants import walk_past
from .passing.empty import holding, passes
from .skip import ChapterSkip, chapter_skip, stop_day
from .slots import day_facts, enter
from .state import Open, State
from .supply.schedule import WEEK_DAYS
from .wait import Due, WaitPreview, preview_wait
from .world import World


@dataclass(frozen=True)
class Ahead:
    """A beat still ahead of the player in the current slot, and what letting it go does."""

    beat: str
    """The visit or scene id."""
    kind: Literal["diagnosis", "trade", "scene"]
    """The beat's kind: a visit's own, or `"scene"`."""
    effect: Literal["commission", "leaves", "settles", "unseen", "asks_nothing"]
    """`"commission"` (a diagnosis visit with a deadline: it goes onto the ledger, `due` set), `"leaves"` (a visit with
    nothing to open: the villager goes, result `"left"`, or nothing recorded for an ordinary customer), `"settles"` (a trade visit that `settles`: its trade is made as
    they go, result `"traded"`, or `"left"` when the shop holds none of what it wants), `"unseen"` (a scene goes unseen, result `"seen"`) or
    `"asks_nothing"` (a visit still asking its terms goes, its work owed and its terms closed on nothing:
    `counter/terms.py`)."""
    due: int | None
    """The last day the commission may be served; None unless `effect` is `"commission"`."""
    takes: tuple[str, ...] = ()
    """The commissions whose remedy set aside the villager takes as the beat goes (`counter/aside.py`), in ledger order:
    each concludes with its outcome, off the ledger."""
    collects: str | None = None
    """The remedy a scene takes from stock as it goes, result `"handed"`: only the beat at the counter collects."""


@dataclass(frozen=True)
class Stay:
    """A lapsed commission's object left callable (`call_work`'s `stays_until`). With `gone` False, a commission of
    `lapses` whose object stays: `day` is the last night it can be called. With `gone` True, that object going as the
    day begins: `day` is the last night it could be called, and no result is recorded."""

    day: int
    ref: str
    """The visit id."""
    gone: bool


@dataclass(frozen=True)
class EndSlotPreview:
    ahead: tuple[Ahead, ...]
    """Every beat still ahead in this slot, in the order they go; empty when the counter is empty."""
    hours_unspent: int
    """The hours left in the slot that go unspent: `state.hours_left` (0 in a closed slot)."""
    next_slot: Slot
    """The slot play lands in: the next in order (the morning after the night), or a later one when the slots between
    are empty and pass on their own."""
    arrives: DayFacts
    """The day play lands on: today; after a night the next day, or the next played day when a skip follows."""
    lapses: tuple[Due, ...]
    """What goes as each new day is entered on the way, in order: the commissions, the ones `ahead` opens included,
    that resolve to `"none"` (their `due` is before it), then the rings that give way (their last day is before it),
    each new day's in turn. Empty when play lands on the same day."""
    stays: tuple[Stay, ...]
    """What `lapses` leaves callable, and what stops being: each lapsing commission whose object stays on the night
    listing, then each such object going, as each new day is entered on the way. Empty when play lands on the same day."""
    skipped: tuple[DayFacts, ...] = ()
    """The days passed without play, from the day after this one through the day before `arrives`, in order; empty when
    play lands today or tomorrow."""
    skip_line: str | None = None
    """The line id, in the shop's voice, the days end on (an arc's `skip_line`); None when `skipped` is empty or the
    skip follows no arc's end."""
    passing: tuple[str, ...] = ()
    """The line ids for what rides along on played days and goes unseen as `skipped` passes (`marsh/figure.py`: `passed`)."""
    wants: tuple[str, ...] = ()
    """The scenes whose want held the slot (`passing/empty.py`, `holding`): ending it walks past them, so they stay on the
    wall but hold no slot again, on any day."""
    past_next: bool = False
    """Play lands beyond the slot that follows this one: a later slot of the day, or a later day than the next, because
    the slots between are empty or days are skipped."""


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


def _ahead(before: State, after: State, world: World, beat: str) -> Ahead:
    visit = visits.visit_of(world, beat)
    kind = "scene" if visit is None else ("diagnosis" if visit.kind == "diagnosis" else "trade")
    was, now = {o.visit for o in before.ledger}, {o.visit for o in after.ledger}
    takes = tuple(o.visit for o in before.ledger if o.set_aside and o.visit not in now)
    scene = world.content.scene_by_id.get(beat)
    collects = scene.collects if scene is not None and (beat, "handed") in after.results[len(before.results):] else None
    if any(o.visit == beat and o.asking for o in before.ledger):
        return Ahead(beat, kind, "asks_nothing", None, takes, collects)
    opened = next((o for o in after.ledger if o.visit not in was), None)
    if opened is not None:
        return Ahead(beat, kind, "commission", opened.due, takes, collects)
    effect = "unseen" if visit is None else "settles" if visit.settles else "leaves"
    return Ahead(beat, kind, effect, None, takes, collects)


def _landing(state: State) -> tuple[Slot, int]:
    """The slot and day after `state`'s: the next slot of the day, the morning of the next day after the night."""
    i = ORDER.index(state.slot)
    return (ORDER[i + 1], state.day) if i + 1 < len(ORDER) else (ORDER[0], state.day + 1)


def _stays(gone: State, world: World, today: int, arrives: int, lapsing: tuple[Open, ...]) -> tuple[Stay, ...]:
    """The stays as play arrives on `arrives`: each lapsing commission whose object stays callable, gone when its last
    night is before `arrives`, then each stay callable `today` that is not on `arrives`."""
    on = tuple(Stay(until, o.visit, until < arrives) for o in lapsing if (until := stays_until(world, o)) is not None)
    kept = {o.visit for o in staying(gone, world, arrives)}
    return on + tuple(Stay(stays_until(world, o) or today, o.visit, True) for o in staying(gone, world, today) if o.visit not in kept)


def _cross(state: State, world: World) -> tuple[State, tuple[Due, ...], tuple[Stay, ...], ChapterSkip | None]:
    """One slot ended: every beat still to come goes, the next slot is entered (after the night, the next day, or the
    next played day when a skip follows) and what is past due lapses. Also what lapsed, the stays, and the skip, if any."""
    gone = let_go.let_go_slot(state, world)
    slot, day = _landing(state)
    if day == state.day:
        return enter(gone, world, day, slot), (), (), None
    if frozen(gone):
        skip = chapter_skip(world, state.day, (), ())
        return dawn(enter(gone, world, day if skip is None else skip.arrives, slot), world), (), (), skip
    lapsing = visits.lapsing(gone, day)
    open_at_dawn = tuple(o for o in gone.ledger if o not in lapsing)
    skip = chapter_skip(world, state.day, open_at_dawn, gone.wall, stop_day(gone, world))
    arrives = day if skip is None else skip.arrives
    lapses = tuple(Due(o.due, "commission", o.visit) for o in lapsing)
    lapses += tuple(Due(last, "ring", h.ring) for last, h in giving_way(gone, world, arrives))
    return dawn(enter(gone, world, arrives, slot), world), lapses, _stays(gone, world, state.day, arrives, lapsing), skip


def settle(state: State, world: World) -> State:
    """`state`, just entered, with every empty slot after it passed on its own (`passing/empty.py`)."""
    while passes(state, world):
        state = _cross(state, world)[0]
    return state


def run_end_slot(state: State, world: World) -> tuple[EndSlotPreview, State]:
    """What `EndSlot()` does from `state`: the preview, and the state it enters before its turn is counted. The command
    commits exactly this state, so what the preview shows is what happens."""
    wants = holding(state, world)
    state = walk_past(state, wants)
    ahead: list[Ahead] = []
    gone, echoes = state, pool_scenes(world)
    for i, (beat, after) in enumerate(let_go.going(state, world)):
        if i == 0 or beat not in echoes:
            ahead.append(_ahead(gone, after, world, beat))
        gone = after
    entered, lapses, stays, skip = _cross(state, world)
    line = None if skip is None else skip.line
    while passes(entered, world):
        entered, more, kept, skip = _cross(entered, world)
        lapses, stays, line = lapses + more, stays + kept, line if skip is None or skip.line is None else skip.line
    skipped = tuple(day_facts(state, world, d) for d in range(state.day + 1, entered.day))
    return EndSlotPreview(tuple(ahead), state.hours_left, entered.slot, day_facts(state, world, entered.day), lapses,
                          stays, skipped, line if skipped else None, passed(state, world, range(state.day + 1, entered.day)),
                          wants, (entered.slot, entered.day) != _landing(state)), entered


def preview_end_slot(state: State, world: World) -> EndSlotPreview:
    """What `EndSlot()` would do from `state`; it is never refused. Changes nothing.
    Invariant: `apply(state, EndSlot(), world)` enters `next_slot` of day `arrives.day` with its full hours (none in a
    slot the calendar closes) and no beat behind; each beat of `ahead` has gone as `effect` says (a pool echo behind the
    counter is not among them: it goes as if it never came, `counter/lapsing/pool_echo.py`), the `Open` entries
    appended to the ledger in order; and exactly the commissions of `lapses` are gone from the ledger, recording
    `"none"` in that order. When `skipped` is not empty the ledger it lands with is empty: a skip never passes open
    work."""
    return run_end_slot(state, world)[0]


@dataclass(frozen=True)
class WeekDay:
    facts: DayFacts
    played: bool
    """Play lands on the day when each slot is ended in turn from now: today, and every day an `EndSlot` arrives on. The
    days a run skips pass without play."""


def week(state: State, world: World) -> tuple[WeekDay, ...]:
    """The `WEEK_DAYS` days from today, each played or passing as ending slot after slot, with everything let go, plays
    out: the same run `preview_end_slot` takes its landing from, carried on from where it lands. Changes nothing."""
    last = state.day + WEEK_DAYS - 1
    played, at = {state.day}, state
    while at.day < last:
        at = run_end_slot(at, world)[1]
        played.add(at.day)
    return tuple(WeekDay(day_facts(state, world, d), d in played) for d in range(state.day, last + 1))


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
