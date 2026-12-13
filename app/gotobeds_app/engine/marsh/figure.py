"""Ebba's figure on the causeway (docs/decisions/marsh.md, "Ebba comes up the causeway with the forbidden work"; story
bible, Story tab, "What you see of it"): the post she stands at, derived from `State.workings`, never stored; whether
the window shows her now; and when a report of where she is is due, for the scenes that say so when it can't.

Posts are counted from the shop outward: she stands at `FAR_POST`, the furthest the window draws, until the forbidden
work brings her nearer, and `BACK_STEP` is the shop's back step, where she stays. Every working but a releasing counts
(a kind added later counts too), `WORKINGS_TO_POST` of them to reach each post, from the nights before the day, so she moves only
overnight and is never seen moving. The window shows her on a clear day (the calendar lists no weather) in a daylight
slot, unless she is at the back step, which the window cannot see.

Once an ending is fixed, its fiction can move her (a `figures` entry of hers on `EndingType`): from its day she stands at
the post it names, or is off the causeway altogether (`stands_at`), and the window and the simulator's report read that.
The fiction can also stand the shopkeeper on the causeway (`shopkeeper_at`), the same shape beside hers or in her place. The reports keep
to the workings' post, since an ending fixes nothing until its own scenes say so and riders stop once it is fixed.

When she is at the back step, the content's `at_step` scene comes first on the morning of the day she arrives there
(`arrival_day`), which is a beat and so stops a skip or a wait; on every played day's morning after it rides along after
the morning's own beats (`at_step`), saying the figure's `again` line in place of the scene's on a day she has not just moved (`step_lines`), and on days that pass unplayed it rides along unseen, and the skip and wait previews list the figure's short `passing` line (`passed`). The
reports are riding scenes (`days.riding`): a report's `when` names the post on `hold`'s `report` reading, which is her
post on a played day unless the window shows her there today or did on a played clear day since she reached it
(`report_due`; it never shows the back step, so that post's report is always due). The scene's own `when` says the rest:
once, and not while she is wary. The gauge scene rides after them and names every post, so it is only ever told on a
morning she has come nearer."""

from bisect import bisect_right

from ..day import Slot
from ..endings.after import frozen
from ..content import Stand
from ..state import State
from ..world import World
from .posts import BACK_STEP, FAR_POST, STAYS_AWAY, WORKINGS_TO_POST


def _nights(state: State, day: int) -> list[int]:
    """The nights, before `day`, of every working that brings her nearer, in order."""
    return [d for d, kind in state.workings if d < day and kind not in STAYS_AWAY]


def arrival_day(state: State) -> int | None:
    """The first day she stands at the back step, once the workings so far bring her there; None before."""
    needed = WORKINGS_TO_POST[-1]
    nights = [d for d, kind in state.workings if kind not in STAYS_AWAY]
    return None if len(nights) < needed else nights[needed - 1] + 1


def post_on(state: State, day: int) -> int:
    """The post she stands at on `day`, from the workings so far."""
    return FAR_POST - bisect_right(WORKINGS_TO_POST, len(_nights(state, day)))


def _reached(state: State, day: int) -> int:
    """The first day she stood where she stands on `day`; 1 while she is still at `FAR_POST`."""
    nearer = FAR_POST - post_on(state, day)
    return 1 if nearer == 0 else _nights(state, day)[WORKINGS_TO_POST[nearer - 1] - 1] + 1


def stands_at(state: State, world: World, day: int) -> int | None:
    """The post she stands at on `day`: the fixed ending's move from its day on, otherwise the workings'; None when the
    ending has taken her off the causeway."""
    move = _figure(state, world, "ebba")
    return post_on(state, day) if move is None or day < (move.day or 0) else move.post


def _figure(state: State, world: World, who: str) -> Stand | None:
    """The fixed ending's entry for `who`, if it has one."""
    endings = world.content.endings
    fixed = None if state.ending is None or endings is None else next(
        (e for e in endings.endings if e.id == state.ending.id), None)
    return None if fixed is None else next((f for f in fixed.figures if f.who == who), None)


def shopkeeper_at(state: State, world: World, day: int) -> int | None:
    """The post the shopkeeper stands at on `day`, from the fixed ending's figure for them; None when it has none or it
    puts them off the causeway."""
    stands = _figure(state, world, "shopkeeper")
    return None if stands is None or day < (stands.day or 0) else stands.post


def is_clear(world: World, day: int) -> bool:
    return world.calendar.facts(day).weather is None


def seen_posts(state: State, world: World) -> tuple[int, ...]:
    """The posts the window shows a figure at now, hers first; empty when it shows none."""
    if state.slot is Slot.NIGHT or not is_clear(world, state.day):
        return ()
    posts = (stands_at(state, world, state.day), shopkeeper_at(state, world, state.day))
    return tuple(p for p in posts if p is not None and p != BACK_STEP)


def moved(state: State, day: int) -> bool:
    """Her post on `day` is not the one she stood at the day before: where she has just come to."""
    return post_on(state, day) != post_on(state, day - 1)


def step_lines(state: State, world: World, scene: str, lines: tuple[str, ...]) -> tuple[str, ...]:
    """`lines` for her back-step scene on the day she has just moved to her post; on every other day the figure's `again`
    line for the scene played n times before (counted from `State.results`), the last one past the end."""
    figure = world.content.figure
    if figure is None or not figure.again or scene != figure.at_step or moved(state, state.day):
        return lines
    played = sum(1 for beat, _ in state.results if beat == scene)
    return (figure.again[min(max(played - 1, 0), len(figure.again) - 1)],)


def at_dawn(state: State, world: World, day: int) -> tuple[str, ...]:
    """The scene that comes first on `day`'s morning: hers at the back step, on the day she arrives there."""
    figure = world.content.figure
    if figure is None or post_on(state, day) != BACK_STEP or day != arrival_day(state):
        return ()
    return (figure.at_step,)


def at_step(state: State, world: World, day: int) -> tuple[str, ...]:
    """The scene that rides along after the morning's own beats: hers at the back step, on any played day after the day
    she arrives there."""
    figure = world.content.figure
    if figure is None or post_on(state, day) != BACK_STEP or day == arrival_day(state):
        return ()
    return (figure.at_step,) if day in world.content.played_by_day else ()


def passed(state: State, world: World, days: range) -> tuple[str, ...]:
    """The lines the previews list for what goes unseen as `days` pass: hers at the back step, when she stands there on
    one of them (never on the day she arrives, which stops the days). None once an ending is fixed: then only its own
    scenes come (`endings/after.py`)."""
    figure = world.content.figure
    arrival = arrival_day(state)
    if figure is None or frozen(state) or not any(post_on(state, d) == BACK_STEP and d != arrival for d in days):
        return ()
    return (figure.passing,)


def report_due(state: State, world: World, day: int) -> int | None:
    """The post whose report is due on played day `day`'s morning, or None: where she stands, unless that is the far post
    or the window shows her there on `day` or on a played clear day since she reached it (it never shows the back step,
    so that post's report is always due)."""
    at = post_on(state, day)
    if at == FAR_POST:
        return None
    if at == BACK_STEP:
        return at
    since = _reached(state, day)
    shown = is_clear(world, day) or any(since <= d.day < day and is_clear(world, d.day) for d in world.content.days.played)
    return None if shown else at
