"""The walk into the marsh under the simulator's checks: from the night the years run out, ending the night and the
walk's scenes break no invariant, and play is over once its morning is done, the walk fixed. A seeded player walks in
too, but only while the tuning takes it there; this run keeps the walk checked whatever the tuning."""
from gotobeds_app.engine import EndSlot, Next, close_scenes, counter, over, walk_day
from gotobeds_app.sim.step import attempt
from tests.ending_contract.shipped_walk import shipped_world
from tests.ending_contract.test_walk import crossing


def test_the_walk_and_the_days_after_it_break_no_invariant() -> None:
    w, state = shipped_world(), crossing()
    seen: list[str] = []
    for _ in range(12):
        if state.ending is not None and over(state, w):
            break
        beat = counter(state, w)
        if beat is not None and beat not in close_scenes(w.content):
            seen.append(beat)
        after, found = attempt(state, EndSlot() if beat is None else Next(), w)
        assert found == [] and after is not None
        state = after
    assert seen == ["marsh_dawn", "marsh_years", "marsh_figure"]
    assert state.ending is not None and state.ending.id == "into_the_marsh" and over(state, w)
    assert state.day == walk_day(state, w)
