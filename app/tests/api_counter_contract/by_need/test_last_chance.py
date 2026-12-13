"""A visitor at the counter owed a remedy with none set aside: whether this visit is the promise's last chance
(`OwingView.last_chance`; #965), which decides whether the row says she goes without it or that it is not ready."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.services import shipped

from .lib import said

WORLD = shipped().world()


def owing(day: int, due: int):
    state = replace(engine.new_game(1, WORLD), day=day, slot=engine.Slot.MORNING, stock=(),
                    ledger=(engine.Open("bryony_gran_tired", due, "sleep_tea", "bryony_sleep_tea"),))
    view = counter_view(state, WORLD)
    assert view is not None and view.beat == "bryony_still_waiting" and view.owing is not None
    return view.owing


def test_a_visit_before_the_due_day_is_not_the_last_chance() -> None:
    assert owing(4, 13).last_chance is False


def test_a_visit_on_the_due_day_is_the_last_chance() -> None:
    assert owing(4, 4).last_chance is True


def test_a_scene_let_go_on_the_last_chance_ends_on_the_commissions_left_exit() -> None:
    visit = WORLD.content.visit_by_id["tom_ache_stiff"]
    state = replace(engine.new_game(1, WORLD), day=20, slot=engine.Slot.MORNING, stock=(), next_up=("tom_lady_day",),
                    ledger=(engine.Open("tom_ache_stiff", 20, "mustard_plaster", "gave_mustard"),))
    assert engine.counter(state, WORLD) == "tom_lady_day"
    command = engine.Next()
    lines, _ = said_lines(state, engine.apply(state, command, WORLD), command, WORLD)
    assert [said(x) for x in lines] == ["\"I'll manage,\" Tom says, to the doorframe, and goes back down to the staithe."]
    early = replace(state, ledger=(engine.Open("tom_ache_stiff", 24, "mustard_plaster", "gave_mustard"),))
    assert said_lines(early, engine.apply(early, command, WORLD), command, WORLD)[0] == []
    assert visit.leaves["left"] == "tom_customer_goes_left"
