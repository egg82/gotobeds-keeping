"""The line that says a name was written on Ebba's list (docs/decisions/marsh.md, "The keeper is shown writing the name"):
the command that writes the name says it after its reply (`views/said.py`), in the front room or at night."""

from dataclasses import replace

from .... import engine
from ...line_views import LineView, line_view


def list_line(state: engine.State, world: engine.World, vignette: engine.Vignette, with_forecast: bool) -> LineView:
    """`vignette`'s line with the name written on its line of the list filled in; with `with_forecast` and the coming Saturday
    moving only because of that name, the vignette's `moves` sentence read on after it."""
    assert vignette.names is not None
    name = engine.list_names(state, world)[vignette.names - 1]
    view = line_view(world.content, vignette.line, state, {"name": engine.full_name_of(world, name)})
    if with_forecast and vignette.moves is not None and engine.hold_band(state, world, "forecast") == "ahead":
        more = line_view(world.content, vignette.moves, state).spans
        view = view.model_copy(update={"spans": [*view.spans, more[0].model_copy(update={"text": " " + more[0].text}), *more[1:]]})
    return view


def list_lines_written(before: engine.State, after: engine.State, command: engine.Command, world: engine.World) -> list[LineView]:
    """The lines for the names `after` has that `before` lacks, each with the forecast's sentence unless `command` is a
    releasing, whose preview already said the mark moves. The forecast is read on the day and slot of `before`, where the
    line is said: the command may land on the very Saturday it speaks of."""
    idle = world.content.idle
    if idle is None:
        return []
    forecast = not isinstance(command, engine.Unthread)
    here = replace(after, day=before.day, slot=before.slot)
    return [list_line(here, world, next(v for v in idle.closings if v.names == n + 1), forecast)
            for n in range(len(engine.list_names(before, world)), len(engine.list_names(after, world)))]
