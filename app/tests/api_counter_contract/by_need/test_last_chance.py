"""A visitor at the counter owed a remedy with none set aside: whether this visit is the promise's last chance
(`OwingView.last_chance`; #965), which decides whether the row says she goes without it or that it is not ready."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.services import shipped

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
