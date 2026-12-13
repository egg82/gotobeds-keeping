"""What the Assessor writes down (docs/decisions/marsh.md, "The weighing writes down a rare item"). A stage that `writes`
names, when its scene is seen, the first rare ingredient the shelves hold (in the weighing's order, `Ingredient.rare`)
that none of its earlier showings wrote, or when every one held was written before, the one written most recently; the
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


def note_written(state: State, world: World, scene: str) -> State:
    """`state` with the item the scene's stage writes down recorded as the scene's result, when it writes one."""
    stage = stage_of(world, scene)
    item = to_write(state, world, scene) if stage is not None and stage.writes else None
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
    return to_write(state, world, source.scene) if stage.writes and (at_counter or not seen) else item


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
