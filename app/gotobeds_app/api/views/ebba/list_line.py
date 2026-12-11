"""The line that says a name was written on Ebba's list (docs/decisions/marsh.md, "The keeper is shown writing the name"):
a front-room closing says it (`engine/counter/idle.py`), a releasing at night says it with its reply (`views/said.py`)."""

from .... import engine
from ...line_views import LineView, line_view


def list_line(state: engine.State, world: engine.World, vignette: engine.Vignette, with_forecast: bool) -> LineView:
    """`vignette`'s line with the name written on its line of the list filled in; with `with_forecast` and the coming Saturday
    moving only because of that name, the vignette's `moves` sentence read on after it."""
    assert vignette.names is not None
    name = engine.list_names(state, world)[vignette.names - 1]
    view = line_view(world.content, vignette.line, state, {"visitor": engine.first_name_of(world, name)})
    if with_forecast and vignette.moves is not None and engine.hold_band(state, world, "forecast") == "ahead":
        more = line_view(world.content, vignette.moves, state).spans
        view = view.model_copy(update={"spans": [*view.spans, more[0].model_copy(update={"text": " " + more[0].text}), *more[1:]]})
    return view


def list_lines_written(before: engine.State, after: engine.State, world: engine.World) -> list[LineView]:
    """The lines for the names `after` has that `before` lacks, that a releasing wrote (the closings leave those to it)."""
    idle = world.content.idle
    if idle is None:
        return []
    names = engine.list_names(after, world)
    said = [n for n in range(len(engine.list_names(before, world)), len(names)) if engine.releasing_wrote(world, names[n])]
    return [list_line(after, world, next(v for v in idle.closings if v.names == n + 1), False) for n in said]
