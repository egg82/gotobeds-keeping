"""What the Assessor writes down (docs/decisions/marsh.md, "The weighing writes down a rare item"). A stage that `writes`
names, when its scene is seen, the first rare ingredient the shelves hold (in the weighing's order, `Ingredient.rare`)
that none of its earlier showings wrote, or when every one held was written before, the one written most recently; the
scene records it as a result of its own, ahead of its `"seen"`: `(scene, ingredient id)`. A stage that `cites` reads that
record back, so its visit names the item the weighing wrote though the shelves have changed since; one that also `takes`
takes every unit of it held into the county's keeping (docs/decisions/marsh.md, "The notice takes what the weighing
wrote") and records what it took the same way. No source of stock is kept: nothing is ever booked, so every rare item
held is one the ledger cannot account for."""

from ..content import Stage
from ..content.assessor import ItemLines
from ..state import State, replace
from ..stock import take
from ..world import World
from .figure import step_lines


def stage_of(world: World, scene: str) -> Stage | None:
    """The stage whose scene is `scene`."""
    law = world.content.assessor
    return None if law is None else next((s for s in law.stages if s.scene == scene), None)


def showings(state: State, scene: str) -> tuple[str | None, ...]:
    """What each showing of `scene` recorded ahead of its `"seen"`, in order; None for one that recorded nothing."""
    rows = state.results
    return tuple(rows[i - 1][1] if i > 0 and rows[i - 1][0] == scene and rows[i - 1][1] != "seen" else None
                 for i in range(len(rows)) if rows[i] == (scene, "seen"))


def to_write(state: State, world: World, scene: str) -> str | None:
    """What the weighing whose scene is `scene` writes now: the first rare ingredient held, in the weighing's order, that
    no earlier showing wrote; else the held one written most recently; None when none is held."""
    order = sorted((i for i in world.content.ingredients if i.rare is not None), key=lambda i: i.rare or 0)
    held = [i.id for i in order if state.held(i.id) > 0]
    before = [x for x in showings(state, scene) if x is not None]
    fresh = next((x for x in held if x not in before), None)
    return fresh if fresh is not None else next((x for x in reversed(before) if x in held), None)


def _to_take(state: State, world: World, stage: Stage) -> str | None:
    """What a visit at a stage that `takes` takes now: the item it cites, when the shelves hold it."""
    item = written(state, world, stage, True) if stage.takes else None
    return item if item is not None and state.held(item) > 0 else None


def note_written(state: State, world: World, scene: str) -> State:
    """`state` with the item the scene's stage writes down, or takes off the shelves, recorded as the scene's result."""
    stage = stage_of(world, scene)
    if stage is not None and stage.takes:
        item = _to_take(state, world, stage)
        state = state if item is None else take(state, ((item, state.held(item)),))
    else:
        item = to_write(state, world, scene) if stage is not None and stage.writes else None
    return state if item is None else replace(state, results=(*state.results, (scene, item)))


def _latest(state: State, scene: str) -> tuple[bool, str | None]:
    """Whether the scene was seen, and what its latest showing recorded."""
    shown = showings(state, scene)
    return bool(shown), shown[-1] if shown else None


def written(state: State, world: World, stage: Stage, at_counter: bool) -> str | None:
    """The ingredient id the visit at `stage` names, or None: for a stage that `writes`, what the shelves hold while its
    scene is being shown, else what its latest showing recorded; for one that `cites`, what the cited stage recorded."""
    law = world.content.assessor
    source = stage if stage.writes else next((s for s in law.stages if s.id == stage.cites), None) if law is not None else None
    if source is None:
        return None
    seen, item = _latest(state, source.scene)
    return to_write(state, world, source.scene) if stage.writes and (at_counter or not seen) else item


def took(state: State, world: World, stage: Stage, at_counter: bool) -> bool:
    """A visit at a stage that `takes` takes its item: while its scene is at the counter, the shelves hold it; after,
    its latest showing recorded it."""
    return _to_take(state, world, stage) is not None if at_counter else _latest(state, stage.scene)[1] is not None


def _before(state: State, stage: Stage, at_counter: bool) -> tuple[str | None, ...]:
    """What each showing of the stage's scene before the one the visit is recorded (`showings`): while it is at the
    counter, every showing so far; after, all but the latest."""
    shown = showings(state, stage.scene)
    return shown if at_counter else shown[:-1]


def _found_lines(found: ItemLines, item: str, before: tuple[str | None, ...]) -> tuple[str, ...]:
    """`found.same` when the stage's previous showing recorded `item`, `found.new` when it recorded another, else (or
    when the stage has none of those) `found.lines`."""
    last = before[-1] if before else None
    return found.lines if last is None else (found.same if last == item else found.new) or found.lines


def item_lines(state: State, world: World, scene: str, lines: tuple[str, ...], at_counter: bool) -> tuple[str, ...]:
    """`lines`, or on a stage played n times before its nth again-scene's lines (the last one past the end), with the
    stage's `found` lines (`_found_lines`) added after the line named by `found.after` or the again-scene's `after` when
    the visit names an item, its `took` lines after those when it takes it, and the `instead` lines in place of the ones
    they name. A scene that is no stage's is Ebba's back-step scene or nothing (`marsh/figure.py`, `step_lines`)."""
    stage = stage_of(world, scene)
    if stage is None:
        return step_lines(state, world, scene, lines)
    before = _before(state, stage, at_counter)
    again = stage.again[min(len(before), len(stage.again)) - 1] if stage.again and before else None
    lines = lines if again is None else again.lines
    item = None if stage.found is None else written(state, world, stage, at_counter)
    if stage.found is None or item is None:
        return lines
    after, instead = (stage.found.after, stage.found.instead) if again is None else (again.after, again.instead)
    i = lines.index(after) + 1
    taken = stage.found.took if stage.takes and took(state, world, stage, at_counter) else ()
    swaps = dict(instead)
    return tuple(swaps.get(x, x) for x in (*lines[:i], *_found_lines(stage.found, item, before), *taken, *lines[i:]))


def item_fills(state: State, world: World, scene: str, at_counter: bool) -> dict[str, str]:
    """What an `item` span of the scene's lines says, the named ingredient's `said`, and an `item_before` span, the
    `said` of the one the stage's previous showing recorded; each absent when there is none."""
    stage = stage_of(world, scene)
    if stage is None:
        return {}
    before = _before(state, stage, at_counter)
    named = {"item": written(state, world, stage, at_counter), "item_before": before[-1] if before else None}
    said = {i.id: i.said for i in world.content.ingredients if i.said}
    return {k: said[x] for k, x in named.items() if x is not None and x in said}
