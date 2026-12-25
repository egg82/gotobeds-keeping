"""One state answer walks the coming week once (api/views/days/week.py): the strip needs the walk, the cart's line does not."""
import pytest

from gotobeds_app import engine
from gotobeds_app.api.play_views import state_view
from gotobeds_app.api.views.days import week as week_views
from gotobeds_app.services import shipped


@pytest.mark.xfail(strict=True, reason="cart_line walks the week the strip has already walked")
def test_one_answer_walks_the_week_once(monkeypatch: pytest.MonkeyPatch):
    world, real = shipped().world(), engine.week
    asked: list[int] = []

    def counted(state: engine.State, world: engine.World):
        asked.append(state.day)
        return real(state, world)

    monkeypatch.setattr(week_views.engine, "week", counted)
    state_view(1, engine.new_game(1, world), world)
    assert len(asked) == 1
