"""The Assessor (docs/decisions/marsh.md, "The Assessor reads the chalk"; story bible, Story tab, "The law"): Cobb comes
on the days of the content's `visits_on` event and reads the church door. Everything here is derived from the readings
(`hold.readings`), never stored, so replay gives the same answer.

The ladder. Each stuck reading since day one takes him up one step, up to the top stage's `level`, and each reading that
moves takes him down one, never below 0 (design ruling on #92). A visit reads the readings chalked before its day; he stands at the highest stage whose
`level` that reaches, or at none. What a stage does is its fields: `book_away_days` sends Ebba's recipe book to the
county from the visit's day (a visit while it is away does not extend it), `seal_nights` seals the back room's nights
from the visit's own. A visit is known once every reading before it is chalked, so its stage, the book's absence and the
sealed nights are certain from the Saturday before, and a deadline check meets them as it meets any closure."""

from collections import OrderedDict
from dataclasses import dataclass

from ..content import Assessor, Recipe, Stage
from ..endings.after import frozen
from ..state import State, replace
from ..supply.schedule import WEEK_DAYS
from ..world import World
from ..standing.blank_list import written_on
from .hold import Reading, readings


@dataclass(frozen=True)
class Call:
    """One of the Assessor's visits."""
    day: int
    level: int
    """Steps up the ladder as he reads the door."""
    stage: Stage | None
    """The stage he stands at; None below the first, when the visit does nothing."""


def _stage(world: World, level: int) -> Stage | None:
    law = world.content.assessor
    return None if law is None else next((s for s in reversed(law.stages) if level >= s.level), None)


def _top(world: World) -> int:
    law = world.content.assessor
    return 0 if law is None else law.stages[-1].level


def _climb(level: int, reading: Reading, top: int) -> int:
    """No higher than the top stage, so one moving week always takes him back a stage."""
    return min(level + 1, top) if reading.stuck else max(level - 1, 0)


@dataclass(frozen=True)
class _Ladder:
    calls: tuple[Call, ...]
    level: int
    absences: tuple[tuple[int, int], ...]
    sealed: frozenset[int]


_EMPTY = _Ladder((), 0, (), frozenset())
_MEMO: OrderedDict[tuple[int, tuple[tuple[int, str], ...], frozenset[int], int], tuple[World, _Ladder]] = OrderedDict()
"""A memo of `_work_out`, a pure function of the world, the workings and the day: every shut-slot check asks for the
ladder, and working it out each time tripled a simulated run. The world is kept beside its entry, so its id is not
reused while the entry lives."""
_MEMO_SIZE = 256


def _could_act(state: State, world: World) -> bool:
    """Enough workings exist to have climbed to the first stage: a cheap answer before any ladder is worked out."""
    law = world.content.assessor
    if law is None or world.calendar.water is None:
        return False
    worked = sum(1 for _, kind in state.workings if kind != "releasing")
    return worked >= law.stages[0].level


def _work_out(state: State, world: World, law: Assessor, read_on: str) -> _Ladder:
    chalked = [r for r in readings(state, world) or () if r.day > 0]
    top, upto = _top(world), world.calendar.next_start(state.day, read_on) or state.day
    out: list[Call] = []
    level, i = 0, 0
    day = world.calendar.next_start(0, law.visits_on)
    while day is not None and day <= upto:
        while i < len(chalked) and chalked[i].day < day:
            level, i = _climb(level, chalked[i], top), i + 1
        out.append(Call(day, level, _stage(world, level)))
        day = world.calendar.next_start(day, law.visits_on)
    now = 0
    for r in chalked:
        now = _climb(now, r, top)
    away: list[tuple[int, int]] = []
    for c in out:
        if c.stage is not None and c.stage.book_away_days and (not away or c.day >= away[-1][1]):
            away.append((c.day, c.day + c.stage.book_away_days))
    sealed = frozenset(d for c in out if c.stage is not None for d in range(c.day, c.day + c.stage.seal_nights))
    return _Ladder(tuple(out), now, tuple(away), sealed)


def _ladder(state: State, world: World) -> _Ladder:
    law, water = world.content.assessor, world.calendar.water
    if law is None or water is None:
        return _EMPTY
    key = (id(world), state.workings, written_on(state, world), state.day)
    hit = _MEMO.get(key)
    if hit is not None and hit[0] is world:
        _MEMO.move_to_end(key)
        return hit[1]
    ladder = _work_out(state, world, law, water.read_on)
    _MEMO[key] = (world, ladder)
    if len(_MEMO) > _MEMO_SIZE:
        _MEMO.popitem(last=False)
    return ladder


def level_now(state: State, world: World) -> int:
    """Steps up the ladder as the door stands on `state.day`."""
    return _ladder(state, world).level


def calls(state: State, world: World) -> tuple[Call, ...]:
    """Every visit from day one that is known on `state.day`: the past ones, and the next while every reading before it
    is chalked."""
    return _ladder(state, world).calls


def book_absences(state: State, world: World) -> tuple[tuple[int, int], ...]:
    """(first day away, day it comes back) for each time the book went to the county, in order; one visit while it is
    away does not extend it."""
    return _ladder(state, world).absences if _could_act(state, world) else ()


def book_back(state: State, world: World, day: int) -> int | None:
    """The day Ebba's recipe book comes back, when it is away on `day`; else None."""
    return next((back for away, back in book_absences(state, world) if away <= day < back), None)


def by_heart(state: State, recipe: Recipe) -> bool:
    """The recipe is known by heart, so it is made without the book: made at least once, and its hours have reached
    the last entry of its list (a forgotten recipe has lost its count)."""
    return dict(state.made).get(recipe.id, 0) >= max(len(recipe.hours) - 1, 1)


def sealed_nights(state: State, world: World) -> frozenset[int]:
    """The days whose night the back room is sealed, as known on `state.day`."""
    return _ladder(state, world).sealed if _could_act(state, world) else frozenset()


def sealed_until(state: State, world: World, day: int) -> int | None:
    """When the night of `day` is sealed, the first day after it whose night is not; else None."""
    nights = sealed_nights(state, world)
    if day not in nights:
        return None
    while day in nights:
        day += 1
    return day


def warns_of(world: World, stage: Stage | None) -> bool:
    """Wat warns before a visit at this stage: at the content's `warning_from` stage or higher."""
    law = world.content.assessor
    return law is not None and stage is not None and stage.level >= law.warning_from


def _played(world: World, day: int) -> bool:
    return day in world.content.played_by_day


def eve_of(world: World, today: int, visit_day: int) -> bool:
    """`today` is the last played day before the visit on `visit_day`, no more than a week ahead of it: the day Wat
    warns of the visit on."""
    return (_played(world, today) and 0 < visit_day - today <= WEEK_DAYS
            and not any(today < d < visit_day for d in world.content.played_by_day))


def riders(state: State, world: World, day: int) -> tuple[str, ...]:
    """What rides along on `day`'s morning when it is a played day: Wat's warning on the last played day before a visit
    at a stage he warns of (its own `when` decides who warns). The visit's own scene is the afternoon's (`own_scene`)."""
    law = world.content.assessor
    if law is None or law.warning is None or not _could_act(state, world):
        return ()
    stage = next((c.stage for c in calls(state, world) if eve_of(world, day, c.day)), None)
    return (law.warning,) if warns_of(world, stage) else ()


def own_scene(state: State, world: World, day: int) -> tuple[str, ...]:
    """What plays on `day`'s afternoon when his visit stands at a stage, after the day's placed beats: the stage's scene,
    opened by the content's call unless the day is played and its own beats open it (docs/decisions/marsh.md, "A stage's day is
    played")."""
    law = world.content.assessor
    if law is None or not _could_act(state, world):
        return ()
    stage = next((c.stage for c in calls(state, world) if c.day == day), None)
    if stage is None:
        return ()
    return (*(() if law.call is None or _played(world, day) else (law.call,)), stage.scene)


def own_day(state: State, world: World) -> int | None:
    """The first day after today, up to the last played day, on which a visit reaches a stage and no played morning
    stops the skip already, with no further working made; None when frozen or none. The skip and the wait stop there, as
    at a beat with nothing placed."""
    played = world.content.days.played
    if frozen(state) or not played or played[-1].day <= state.day or not _could_act(state, world):
        return None
    last = replace(state, day=played[-1].day)
    return min((c.day for c in calls(last, world) if state.day < c.day <= last.day and c.stage is not None
                and not _played(world, c.day)), default=None)


@dataclass(frozen=True)
class Upcoming:
    """The Assessor's next visit after today: its stage when every reading before it is chalked (`known`), otherwise
    the stage the next reading would bring, stuck or moving."""
    day: int
    known: bool
    stage: Stage | None
    if_stuck: Stage | None
    if_moving: Stage | None


def last_call(state: State, world: World) -> Call | None:
    """His latest visit on or before `state.day` (today's counts from the morning: he comes at ten)."""
    return next((c for c in reversed(calls(state, world)) if c.day <= state.day), None)


def next_call(state: State, world: World) -> Upcoming | None:
    law = world.content.assessor
    day = None if law is None else world.calendar.next_start(state.day, law.visits_on)
    if day is None:
        return None
    known = next((c for c in calls(state, world) if c.day == day), None)
    if known is not None:
        return Upcoming(day, True, known.stage, known.stage, known.stage)
    level, top = level_now(state, world), _top(world)
    return Upcoming(day, False, None, _stage(world, min(level + 1, top)), _stage(world, max(level - 1, 0)))


def scene_lines(state: State, world: World, lines: tuple[str, ...]) -> tuple[str, ...]:
    """The line ids a scene says: each line a shown sign stands in for (`Sign.instead_of`) is the sign's line while the sign
    shows, as the plaque reads it (the stage the door stands at, `level_now`)."""
    law = world.content.assessor
    if law is None or not any(g.instead_of for g in law.signs):
        return lines
    level = level_now(state, world)
    shown = {g.start for g in law.signs if g.instead_of} & {s.id for s in law.stages if level >= s.level}
    swaps = {g.instead_of: g.line for g in law.signs if g.instead_of and g.start in shown}
    return tuple(swaps.get(x, x) for x in lines)


def stage_now(state: State, world: World) -> Stage | None:
    """The stage the door stands at today, for the signs."""
    return _stage(world, level_now(state, world))
