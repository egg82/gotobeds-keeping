"""The counter says an opening line only while its `when` holds (`engine/counter/news.py`): the same visit, shown
under a state where the line's `when` holds and one where it does not."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.line_views import LineView
from gotobeds_app.services import shipped
from tests.guided import past_guided

WORLD = shipped().world()
VISIT = "bryony_keep_gran"


def _with_when(visit: engine.Visit, when: engine.When) -> engine.World:
    whens = (None,) * (len(visit.opening) - 1) + (when,)
    swapped = tuple(replace(v, opening_when=whens) if v.id == visit.id else v for v in WORLD.content.visits)
    return replace(WORLD, content=replace(WORLD.content, visits=swapped))


def _view(state: engine.State, world: engine.World) -> list[LineView]:
    view = counter_view(state, world)
    assert view is not None
    return view.lines


def test_the_last_opening_line_is_said_only_while_its_when_holds() -> None:
    state = past_guided(engine.new_game(1, WORLD), WORLD)
    while engine.counter(state, WORLD) != VISIT:
        state = engine.apply(state, engine.EndSlot(), WORLD)
    visit = WORLD.content.visit_by_id[VISIT]
    last = visit.opening[-1]
    slept = engine.When(None, ("slept",), slept="today")
    awake = engine.When(None, ("awake",), slept="today")
    said = {name: [ln.id for ln in _view(state, w)] for name, w in (("holds", _with_when(visit, awake)), ("fails", _with_when(visit, slept)))}
    assert last in said["holds"] and last not in said["fails"]
    assert said["fails"] == [x for x in said["holds"] if x != last]
