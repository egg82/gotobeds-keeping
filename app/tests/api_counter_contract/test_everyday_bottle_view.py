"""An everyday bottle as the counter shows it: its pick names the case the page opens over the counter, the visit's
`serve_hours` is the hour the `bottle` command takes, and the case table says it is everyday."""
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.bottle import bottle_view
from gotobeds_app.content.callings import bottle_table_of
from gotobeds_app.engine import SERVE_HOURS
from tests.minigames.bottle.sample import first
from tests.minigames.bottle.test_counter_bottle import here, world


def test_the_pick_names_its_case_and_the_hour_it_takes() -> None:
    w = world()
    view = counter_view(here(w), w)
    assert view is not None and view.picks is not None
    assert [(p.pick, p.daylight and (p.daylight.kind, p.daylight.case)) for p in view.picks] == [("band_called", ("bottle", "first"))]
    assert (view.serve_hours, view.serve_refused, view.declinable) == (SERVE_HOURS, None, False)
    assert bottle_view(bottle_table_of(first(), everyday=True)).everyday is True
