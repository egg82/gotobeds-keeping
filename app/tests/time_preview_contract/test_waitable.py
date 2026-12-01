"""The waitable list is exactly what a wait can do: an entry with a preview is a `WaitFor` that `apply` commits as
`preview_wait` said, an entry without one is a `WaitFor` that `apply` refuses with the entry's code."""
import dataclasses

import pytest

from gotobeds_app.engine import Refused, State, WaitFor, World, apply, calendar_from_data, preview_wait, waitable

from tests.calendar_contract.build import gen_data, ids, random_states
from tests.time_preview_contract.states import played, worlds
from tests.visits_contract import build as b

SEEN: dict[str, int] = {}


def check(state: State, world: World) -> None:
    before = dataclasses.replace(state)
    listed = waitable(state, world)
    assert state == before
    calendar = world.calendar
    assert [(w.id, w.name) for w in listed] == [(x.id, x.name) for x in (*calendar.feasts, *calendar.events)]
    assert [w.kind for w in listed] == ["feast"] * len(calendar.feasts) + ["event"] * len(calendar.events)
    for w in listed:
        assert (w.preview is None) == (w.refused is not None)
        if w.preview is None:
            with pytest.raises(Refused) as caught:
                apply(state, WaitFor(w.id), world)
            assert caught.value.reason == w.refused
            SEEN[str(w.refused)] = SEEN.get(str(w.refused), 0) + 1
        else:
            assert w.preview == preview_wait(state, world, w.id)
            assert apply(state, WaitFor(w.id), world).day == w.preview.arrives.day
            SEEN["landed"] = SEEN.get("landed", 0) + 1


@pytest.mark.parametrize("seed", range(30))
def test_every_listed_wait_commits_or_refuses_as_listed(seed: int) -> None:
    for w in worlds():
        for state in played(seed, w, 60):
            check(state, w)


@pytest.mark.parametrize("seed", range(20))
def test_the_same_over_generated_calendars(seed: int) -> None:
    data = gen_data(seed)
    w = World(calendar_from_data(data))
    for state in random_states(seed, w.calendar, ids(data), 30)[::3]:
        check(state, w)


def test_the_lists_meet_landings_and_both_refusals() -> None:
    for seed in range(30):
        for w in worlds():
            for state in played(seed, w, 60):
                check(state, w)
    assert min(SEEN["landed"], SEEN["no_such_day"], SEEN["played_day_between"]) > 5


def test_the_standard_start_lists_each_event_with_its_name() -> None:
    w = b.standard()
    listed = {x.id: x for x in waitable(b.start(w), w)}
    assert (listed["tue"].name, listed["tue"].kind, listed["tue"].refused) == ("Tue", "event", None)
    assert (listed["thu"].refused, listed["ghost"].refused) == ("played_day_between", "no_such_day")
