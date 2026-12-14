"""Walk a slot's counter from a planted state and return the line ids it plays, in order."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.engine.stock import put
from gotobeds_app.services import shipped

W = shipped().world()


def planted(day: int, results: tuple[tuple[str, str], ...], slot: engine.Slot = engine.Slot.MORNING,
            held: tuple[tuple[str, int], ...] = (), **fields: object) -> engine.State:
    state = replace(engine.State(seed=1, day=day, slot=slot, hours_left=4, turn=0), beat=0, results=results, **fields)
    return put(state, held) if held else state


def walk(state: engine.State) -> list[str]:
    seen: list[str] = []
    for _ in range(120):
        view = counter_view(state, W)
        if view is None:
            return seen
        seen += [x.id for x in view.lines if x.id not in seen]
        state = engine.apply(state, engine.Next(), W)
    raise AssertionError("the counter never closed")


def played(day: int, results: tuple[tuple[str, str], ...], slot: engine.Slot = engine.Slot.MORNING,
           held: tuple[tuple[str, int], ...] = (), **fields: object) -> list[str]:
    return walk(planted(day, results, slot, held, **fields))
