"""A news line that refers back to something another line said waits for that line (#987): Ivy's "since the vestry" is
not said until Hob's line about his mark on the vestry list has been, whichever of the two the counter reaches first."""
from dataclasses import replace

from gotobeds_app.engine import State, new_game
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped

W = shipped().world()
IVY, HOB = "ivy_news_harvest_11", "hob_news_vestry_mark"


def _days_it_holds(state: State) -> list[int]:
    when = next(n.when for p in W.content.villagers for n in p.news if n.line == IVY)
    return [d for d in range(1, 430) if holds(replace(state, day=d), W, when)]


def test_ivys_vestry_line_is_not_said_before_hobs_mark_line_and_is_after() -> None:
    start = new_game(1, W)
    heard = replace(start, said=(("hob_news_bell", HOB, 100),))
    before, after = _days_it_holds(start), _days_it_holds(heard)
    assert before == []
    assert after, "the control: with Hob's line said the window still opens"
