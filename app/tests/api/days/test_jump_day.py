"""The jump day (`api/views/days/jump.py`; docs/decisions/days.md, "Every played day is worth playing"): while the End
preview passes the winter, nothing on screen places a visit, a cart or the chalk on a day inside it: the strip's cells
there carry no label, the cart line and the Assessor's next visit are not said. Where the preview does not jump, all
three stay."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.play_views import StateView, state_view
from gotobeds_app.engine.endings.reached import Reached
from gotobeds_app.services import shipped

WORLD = shipped().world()
START = engine.new_game(1, WORLD)
ENDING_DAY = 284
JUMPS = Reached("spread_thin", "spread", "memories")
STAYS = Reached("everyone_else", "everyone_else", "sleep")


def view(ending: Reached) -> StateView:
    return state_view(1, replace(START, day=ENDING_DAY, ending=ending), WORLD)


def test_nothing_inside_the_jump_is_placed_on_a_day() -> None:
    shown = view(JUMPS)
    inside = [d for d in shown.week if d.day.day > ENDING_DAY]
    assert len(inside) == 6 and not any(d.played for d in inside)
    assert [d.day.village_names for d in inside] == [[]] * 6
    assert [d.day.feast for d in inside] == [None] * 6 and [d.day.events for d in inside] == [[]] * 6
    assert shown.week_cart is None
    assert shown.assessor is not None and shown.assessor.next_visit is None and shown.assessor.warning == []


def test_the_jump_day_itself_keeps_its_label() -> None:
    assert view(JUMPS).week[0].day.village_names == ["Inspector"]


def test_where_the_preview_does_not_jump_the_labels_stay() -> None:
    kept = view(STAYS)
    assert [d.day.village_names for d in kept.week[1:3]] == [["Carter"], ["Chalk"]]
    assert kept.week_cart is not None
    assert kept.assessor is not None and kept.assessor.next_visit is not None
