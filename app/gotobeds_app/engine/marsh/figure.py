"""Ebba's figure on the causeway (docs/decisions.md, "Ebba comes up the causeway with the forbidden work"; story bible,
Story tab, "What you see of it"): the post she stands at, derived from `State.workings`, never stored; whether the window
shows her now; and the scenes that say where she is when it can't.

Posts are counted from the shop outward: she stands at `FAR_POST`, the furthest the window draws, until the forbidden
work brings her nearer, and `BACK_STEP` is the shop's back step, where she stays. Every working but a releasing counts
(a kind added later counts too), `WORKINGS_PER_POST` to a post, from the nights before the day, so she moves only
overnight and is never seen moving. The window shows her on a clear day (the calendar lists no weather) in a daylight
slot, unless she is at the back step, which the window cannot see.

Once an ending is fixed, its fiction can move her (a `figures` entry of hers on `EndingType`): from its day she stands at
the post it names, or is off the causeway altogether (`stands_at`), and the window and the simulator's report read that.
The fiction can also stand the shopkeeper on the causeway (`shopkeeper_at`), the same shape beside hers or in her place. The riders below keep
to the workings' post, since an ending fixes nothing until its own scenes say so and riders stop once it is fixed.

When she is at the back step, the content's `at_step` scene comes first on the morning of the day she arrives there
(`arrival_day`), which is a beat and so stops a skip or a wait, and then on every played day's morning after; on days
that pass unplayed it rides along unseen, and the skip and wait previews list the figure's short `passing` line (`passed`). On a played day the content's report for her post rides along after the morning's
beats, unless the window shows her there today or did on a played clear day since she reached it (it never shows the
back step, so that post's report always rides). The scene's own `when` says whether Bryony gives it: once, and not
while she is wary. The content's `gauge` scene, if any, rides along right after whichever report rides, so it is only
ever told on a morning she has come nearer; its own `when` says which such morning."""

from ..day import Slot
from ..endings.after import frozen
from ..content import Stand
from ..state import State
from ..world import World

FAR_POST = 7
BACK_STEP = 0
WORKINGS_PER_POST = 2
"""A placeholder under #64. The target: a player who says yes to every patron reaches the back step around when the
years run out, while one patron's way (four to six keepings and callings back, their renewals and a forgetting) leaves
her partway up the causeway."""
STAYS_AWAY = frozenset({"releasing"})
"""Kinds of working on `State.workings` that never bring her nearer; every other kind does."""


def _nights(state: State, day: int) -> list[int]:
    """The nights, before `day`, of every working that brings her nearer, in order."""
    return [d for d, kind in state.workings if d < day and kind not in STAYS_AWAY]


def arrival_day(state: State) -> int | None:
    """The first day she stands at the back step, once the workings so far bring her there; None before."""
    needed = (FAR_POST - BACK_STEP) * WORKINGS_PER_POST
    nights = [d for d, kind in state.workings if kind not in STAYS_AWAY]
    return None if len(nights) < needed else nights[needed - 1] + 1


def post_on(state: State, day: int) -> int:
    """The post she stands at on `day`, from the workings so far."""
    return max(BACK_STEP, FAR_POST - len(_nights(state, day)) // WORKINGS_PER_POST)


def _reached(state: State, day: int) -> int:
    """The first day she stood where she stands on `day`; 1 while she is still at `FAR_POST`."""
    needed = (FAR_POST - post_on(state, day)) * WORKINGS_PER_POST
    return 1 if needed == 0 else _nights(state, day)[needed - 1] + 1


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


def at_dawn(state: State, world: World, day: int) -> tuple[str, ...]:
    """The scene that comes first on `day`'s morning: hers at the back step, on the day she arrives there and on any
    played day after."""
    figure = world.content.figure
    if figure is None or post_on(state, day) != BACK_STEP:
        return ()
    if day == arrival_day(state) or any(d.day == day for d in world.content.days.played):
        return (figure.at_step,)
    return ()


def passed(state: State, world: World, days: range) -> tuple[str, ...]:
    """The lines the previews list for what goes unseen as `days` pass: hers at the back step, when she stands there on
    one of them (never on the day she arrives, which stops the days). None once an ending is fixed: then only its own
    scenes come (`endings/after.py`)."""
    figure = world.content.figure
    arrival = arrival_day(state)
    if figure is None or frozen(state) or not any(post_on(state, d) == BACK_STEP and d != arrival for d in days):
        return ()
    return (figure.passing,)


def reports(state: State, world: World, day: int) -> tuple[str, ...]:
    """The report riding along on played day `day`'s morning, after its beats, and the gauge right after it."""
    figure = world.content.figure
    at = post_on(state, day)
    scene = None if figure is None or at == FAR_POST else figure.report(at)
    if figure is None or scene is None:
        return ()
    told = (scene,) if figure.gauge is None else (scene, figure.gauge)
    if at == BACK_STEP:
        return told
    since = _reached(state, day)
    shown = is_clear(world, day) or any(since <= d.day < day and is_clear(world, d.day) for d in world.content.days.played)
    return () if shown else told
