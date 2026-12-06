"""An everyday bottle as the counter shows it: its pick names the case the page opens over the counter, the visit's
`serve_hours` is the hour the `bottle` command takes, the case table says it is everyday, and the bottle says its pick's
lines then its reply's."""
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.bottle import bottle_view
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.content.callings import bottle_table_of
from gotobeds_app.engine import SERVE_HOURS, Daylight, apply
from tests.minigames.bottle.sample import first
from tests.minigames.bottle.test_counter_bottle import BAND, here, world


def test_the_pick_names_its_case_and_the_hour_it_takes() -> None:
    w = world()
    view = counter_view(here(w), w)
    assert view is not None and view.picks is not None
    assert [(p.pick, p.daylight and (p.daylight.kind, p.daylight.case)) for p in view.picks] == [("band_called", ("bottle", "first"))]
    assert (view.serve_hours, view.serve_refused, view.declinable) == (SERVE_HOURS, None, False)
    assert bottle_view(bottle_table_of(first(), everyday=True)).everyday is True


def test_the_bottle_says_the_pick_then_the_reply() -> None:
    w = world()
    before = here(w)
    said, meets = said_lines(before, apply(before, Daylight("v_wil", BAND), w), Daylight("v_wil", BAND), w)
    assert [x.id for x in said] == ["l", "l"] and meets == "request"
