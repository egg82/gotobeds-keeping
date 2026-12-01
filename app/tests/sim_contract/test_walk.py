"""The walk into the marsh under the simulator's checks: from the night the years run out, ending the night, the walk's
scenes and the days after it break no invariant, and play lands past the last played day with the walk fixed. The
seeded players reach the limit only after the ending day, where no working is offered, so this is the run that keeps
the walk checked per pull request."""
from gotobeds_app.engine import EndSlot, Next, counter
from gotobeds_app.sim.step import attempt
from tests.ending_contract.shipped_walk import shipped_world
from tests.ending_contract.test_walk import crossing


def test_the_walk_and_the_days_after_it_break_no_invariant() -> None:
    w, state = shipped_world(), crossing()
    seen: list[str] = []
    for _ in range(12):
        beat = counter(state, w)
        if beat is not None:
            seen.append(beat)
        after, found = attempt(state, EndSlot() if beat is None else Next(), w)
        assert found == [] and after is not None
        state = after
        if state.day > w.content.days.played[-1].day:
            break
    assert seen == ["marsh_dawn", "marsh_years", "marsh_figure"]
    assert state.ending is not None and state.ending.id == "into_the_marsh"
    assert state.day == w.content.days.played[-1].day + 1
