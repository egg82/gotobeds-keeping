"""A working that turns a week's "will stay still" to a move says so on its own price (#977): each working's view
carries `flips_mark` beside `sticks_mark`, from `engine.flips_next`. Day 10 is Wednesday 11 February; the reading
is Saturday 14 February."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.back_room_views import release_work_view
from gotobeds_app.api.app import create_app
from gotobeds_app.services import shipped

WORLD = shipped().world()
NIGHT = replace(engine.new_game(1, WORLD), day=10, slot=engine.Slot.NIGHT, hours_left=6,
                ledger=(engine.Open("wat_kit_renewal", 20, outcome="x", releases="maud_nights"),))


def test_a_releasing_in_a_week_one_keeping_holds_still_flips_the_mark() -> None:
    [work] = release_work_view(replace(NIGHT, workings=((9, "keeping"),)), WORLD)
    assert (work.sticks_mark, work.flips_mark) == (False, True)


def test_a_releasing_in_a_week_that_moves_anyway_flips_nothing() -> None:
    [work] = release_work_view(NIGHT, WORLD)
    assert (work.sticks_mark, work.flips_mark) == (False, False)
    [held] = release_work_view(replace(NIGHT, workings=((8, "keeping"), (9, "keeping"))), WORLD)
    assert (held.sticks_mark, held.flips_mark) == (True, False)


def test_every_view_that_previews_the_mark_says_whether_it_flips() -> None:
    schemas = create_app().openapi()["components"]["schemas"]
    previews = [name for name, s in schemas.items() if "sticks_mark" in s.get("properties", {})]
    assert len(previews) >= 5
    assert [n for n in previews if "flips_mark" not in schemas[n]["properties"]] == []
