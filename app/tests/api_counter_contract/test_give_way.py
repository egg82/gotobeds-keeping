"""What the give-way choice costs beside each remedy (docs/decisions/counter.md, "A choice shows what each way costs"):
the days come from the server, a lapse from the ring's own date and a release from the commission's."""
from dataclasses import replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.api.views.wall.give_way import give_way_view
from gotobeds_app.services import shipped

CASE = "wat_sedge_rings"


@cache
def world() -> engine.World:
    return shipped().world()


def _visit() -> engine.Visit:
    return next(v for v in world().content.visits if v.id == CASE)


def _on_day(day: int) -> engine.State:
    return replace(engine.new_game(1, world()), day=day)


def _costs(state: engine.State) -> dict[str, tuple[str, int, str, int]]:
    view = give_way_view(state, world(), _visit())
    assert view is not None
    return {c.remedy: (c.kind, c.day.day, c.day.weekday, c.day.day_of_month) for c in view.costs}


def test_each_remedy_of_the_case_says_whether_it_lets_the_ring_give_way_or_releases_it_and_when() -> None:
    assert _costs(_on_day(40)) == {
        "ferry_lapse": ("lapse", 43, "monday", 16), "ferry_release": ("release", 43, "monday", 16),
        "alms_lapse": ("lapse", 47, "friday", 20), "alms_release": ("release", 43, "monday", 16),
        "girl_lapse": ("lapse", 47, "friday", 20), "girl_release": ("release", 43, "monday", 16)}


def test_a_release_is_due_where_its_commission_says_and_a_lapse_where_its_ring_does() -> None:
    state = _on_day(40)
    owed = replace(state, ledger=(engine.Open(CASE, 45, None, None, None, None, None, None),))
    later = _costs(owed)
    assert later["ferry_release"][1] == 45 and later["ferry_lapse"][1] == 43


def test_the_choice_is_first_until_a_visit_that_offers_it_is_served() -> None:
    state = _on_day(40)
    first = give_way_view(state, world(), _visit())
    after = give_way_view(replace(state, diagnosed=((CASE, "ferry_wrong", "ferry_lapse"),)), world(), _visit())
    assert first is not None and first.first and after is not None and not after.first


def test_a_visit_with_no_such_choice_has_no_view() -> None:
    other = next(v for v in world().content.visits if v.kind == "diagnosis" and v.id != CASE)
    assert give_way_view(_on_day(40), world(), other) is None
