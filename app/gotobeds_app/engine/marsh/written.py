"""What the Assessor writes down (docs/decisions/marsh.md, "The weighing writes down a rare item"). A stage that `writes`
names the first rare ingredient (`Ingredient.rare`, in data order) the shelves hold when its scene is seen, and the
scene records it as a result of its own, ahead of its `"seen"`: `(scene, ingredient id)`. A stage that `cites` reads that
record back, so its visit names the item the weighing wrote though the shelves have changed since. No source of stock is
kept: nothing is ever booked, so every rare item held is one the ledger cannot account for."""

from ..content import Stage
from ..state import State, replace
from ..world import World


def stage_of(world: World, scene: str) -> Stage | None:
    """The stage whose scene is `scene`."""
    law = world.content.assessor
    return None if law is None else next((s for s in law.stages if s.scene == scene), None)


def rare_held(state: State, world: World) -> str | None:
    """The first rare ingredient the shelves hold, in data order."""
    return next((i.id for i in world.content.ingredients if i.rare and state.held(i.id) > 0), None)


def note_written(state: State, world: World, scene: str) -> State:
    """`state` with the item the scene's stage writes down recorded as the scene's result, when it writes one."""
    stage = stage_of(world, scene)
    item = rare_held(state, world) if stage is not None and stage.writes else None
    return state if item is None else replace(state, results=(*state.results, (scene, item)))


def _recorded(state: State, scene: str) -> tuple[bool, str | None]:
    """Whether the scene was seen, and the item its latest showing wrote down."""
    rows = state.results
    at = next((i for i in range(len(rows) - 1, -1, -1) if rows[i] == (scene, "seen")), None)
    if at is None:
        return False, None
    before = rows[at - 1] if at > 0 else None
    return True, before[1] if before is not None and before[0] == scene and before[1] != "seen" else None


def written(state: State, world: World, stage: Stage, at_counter: bool) -> str | None:
    """The ingredient id the visit at `stage` names, or None: for a stage that `writes`, what the shelves hold while its
    scene is being shown, else what its latest showing recorded; for one that `cites`, what the cited stage recorded."""
    law = world.content.assessor
    source = stage if stage.writes else next((s for s in law.stages if s.id == stage.cites), None) if law is not None else None
    if source is None:
        return None
    seen, item = _recorded(state, source.scene)
    return rare_held(state, world) if stage.writes and (at_counter or not seen) else item


def item_lines(state: State, world: World, scene: str, lines: tuple[str, ...], at_counter: bool) -> tuple[str, ...]:
    """`lines` with the stage's `found` lines added after the line it names when the visit names an item."""
    stage = stage_of(world, scene)
    if stage is None or stage.found is None or written(state, world, stage, at_counter) is None:
        return lines
    i = lines.index(stage.found.after) + 1
    return (*lines[:i], *stage.found.lines, *lines[i:])


def item_fills(state: State, world: World, scene: str, at_counter: bool) -> dict[str, str]:
    """What an `item` span of the scene's lines says: the named ingredient's `said`; empty when none is named."""
    stage = stage_of(world, scene)
    item = None if stage is None else written(state, world, stage, at_counter)
    said = next((i.said for i in world.content.ingredients if i.id == item and i.said), None)
    return {} if said is None else {"item": said}
