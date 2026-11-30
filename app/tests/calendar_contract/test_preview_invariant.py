"""The central invariant: committing a wait is exactly its preview, over many generated states and generated calendars."""
import dataclasses
import random

import pytest

from gotobeds_app.engine import (
    Calendar,
    Refused,
    SLOT_HOURS,
    Slot,
    State,
    WaitFor,
    WaitPreview,
    World,
    apply,
    calendar_from_data,
    preview_wait,
)
from tests.calendar_contract import oracle
from tests.calendar_contract.build import Data, gen_data, ids, random_states


def outcome(state: State, calendar: Calendar, target: str) -> State | str:
    try:
        return apply(state, WaitFor(target), World(calendar))
    except Refused as refused:
        return refused.reason


def preview_outcome(state: State, calendar: Calendar, target: str) -> WaitPreview | str:
    try:
        return preview_wait(state, World(calendar), target)
    except Refused as refused:
        return refused.reason


def check(state: State, calendar: Calendar, data: Data, target: str) -> str:
    """Compare commit, preview and the documented rule for one wait; returns what happened."""
    before = dataclasses.replace(state)
    done, preview = outcome(state, calendar, target), preview_outcome(state, calendar, target)
    assert state == before
    expected = oracle.next_start(data, state.day, target) if target in ids(data) else "unknown"
    if expected == "edge":
        return "edge"
    if isinstance(done, str) or isinstance(preview, str):
        assert done == preview, (target, done, preview)
        assert isinstance(done, str)
        assert done == ("unknown_target" if expected == "unknown" else "no_such_day")
        assert expected in (None, "unknown")
        return done
    assert expected == done.day
    assert (preview.target, preview.due) == (target, ())
    assert preview.arrives == calendar.facts(done.day) == oracle.facts(data, done.day)
    assert preview.days == tuple(calendar.facts(d) for d in range(state.day, done.day))
    assert [f.day for f in preview.days] == list(range(state.day, done.day))
    morning = 0 if Slot.MORNING in preview.arrives.closed else SLOT_HOURS[Slot.MORNING]
    assert done == dataclasses.replace(state, day=done.day, slot=Slot.MORNING, hours_left=morning, turn=state.turn + 1)
    assert preview_wait(state, World(calendar), target) == preview
    return "landed"


@pytest.mark.parametrize("seed", range(40))
def test_commit_matches_preview_over_played_states(seed: int) -> None:
    data = gen_data(seed)
    calendar = calendar_from_data(data)
    targets = ids(data) + ["nobody"]
    states = random_states(seed, calendar, ids(data), 40)
    seen = {check(s, calendar, data, t) for s in states[:: max(1, len(states) // 5)] for t in targets}
    assert seen <= {"landed", "no_such_day", "unknown_target", "edge"}


@pytest.mark.parametrize("seed", range(25))
def test_commit_matches_preview_from_any_day_slot_and_hours(seed: int) -> None:
    data = gen_data(seed + 1000)
    calendar = calendar_from_data(data)
    rng = random.Random(seed)
    for _ in range(8):
        day, slot = rng.randint(1, 900), rng.choice(list(Slot))
        closed = slot in calendar.facts(day).closed
        hours = 0 if closed else rng.randint(0, SLOT_HOURS[slot])
        state = State(seed=seed, day=day, slot=slot, hours_left=hours, turn=rng.randint(0, 50))
        for target in ids(data):
            check(state, calendar, data, target)


def test_the_generated_waits_land_and_refuse_both_ways() -> None:
    results: dict[str, int] = {}
    for seed in range(20):
        data = gen_data(seed)
        calendar = calendar_from_data(data)
        for s in random_states(seed, calendar, ids(data), 40)[:4]:
            for t in ids(data) + ["nobody"]:
                what = check(s, calendar, data, t)
                results[what] = results.get(what, 0) + 1
    assert results.get("landed", 0) > 40
    assert results.get("no_such_day", 0) > 3 and results.get("unknown_target", 0) > 20

