"""Replay with the calendar passed explicitly, and the wire form of WaitFor."""
import json
import random
from typing import Any

import pytest

from gotobeds_app.engine import (
    Calendar,
    Command,
    EndSlot,
    Refused,
    State,
    Wait,
    WaitFor,
    World,
    calendar_from_data,
    from_wire,
    new_game,
    replay,
    to_wire,
)
from tests.calendar_contract.build import cal, event, gen_command, gen_data, ids, play


def accepted(seed: int, n: int) -> tuple[Calendar, list[Command], list[State]]:
    data = gen_data(seed)
    calendar = calendar_from_data(data)
    rng = random.Random(seed + 99)
    commands = [gen_command(rng, ids(data)) for _ in range(n)]
    run = play(seed, calendar, commands)
    good = [c for _, c, after in run if isinstance(after, State)]
    return calendar, good, [new_game(seed, World(calendar))] + [a for _, _, a in run if isinstance(a, State)]


@pytest.mark.parametrize("seed", range(60))
def test_replay_equals_live_play_under_the_same_calendar(seed: int) -> None:
    calendar, good, states = accepted(seed, 40)
    assert replay(seed, good, World(calendar)) == states[-1]
    assert replay(seed, iter(good), World(calendar)) == states[-1]
    assert replay(seed, tuple(good), World(calendar)) == replay(seed, good, World(calendar))


@pytest.mark.parametrize("seed", range(15))
def test_every_prefix_replays_to_the_state_live_play_had_there(seed: int) -> None:
    calendar, good, states = accepted(seed, 30)
    assert [replay(seed, good[:k], World(calendar)) for k in range(len(good) + 1)] == states


def test_a_replayed_log_holding_a_wait_for_runs_the_wait() -> None:
    calendar = cal("2000-01-01", events=[event("sat", {"weekdays": ["saturday"]})])
    state = replay(4, [Wait(1), WaitFor("sat"), EndSlot(), WaitFor("sat")], World(calendar))
    assert (state.day, state.turn, state.seed) == (15, 4, 4)


def test_the_same_log_under_another_calendar_may_refuse() -> None:
    log = [Wait(1), EndSlot(), WaitFor("sat")]
    open_cal = cal("2000-01-01", events=[event("sat", {"weekdays": ["saturday"]})])
    shut = cal("2000-01-01", events=[event("sat", {"weekdays": ["saturday"]}),
                                      event("shut", {"dates": ["2000-01-01"]}, closes=["morning"])])
    assert replay(1, log, World(open_cal)).day == 8
    with pytest.raises(Refused) as caught:
        replay(1, log, World(shut))
    assert caught.value.reason == "slot_closed"
    renamed = cal("2000-01-01", events=[event("sun", {"weekdays": ["sunday"]})])
    with pytest.raises(Refused) as caught:
        replay(1, log, World(renamed))
    assert caught.value.reason == "unknown_target"


def test_the_same_log_may_land_on_other_days_under_another_calendar() -> None:
    log = [WaitFor("x")]
    mon = cal("2000-01-01", events=[event("x", {"weekdays": ["monday"]})])
    wed = cal("2000-01-01", events=[event("x", {"weekdays": ["wednesday"]})])
    assert (replay(1, log, World(mon)).day, replay(1, log, World(wed)).day) == (3, 5)


def test_replay_of_nothing_is_the_new_game_under_that_calendar() -> None:
    shut = cal("2000-01-01", events=[event("shut", {"dates": ["2000-01-01"]}, closes=["morning"])])
    for calendar in (cal(), shut):
        assert replay(3, [], World(calendar)) == new_game(3, World(calendar))
    assert new_game(3, World(shut)).hours_left == 0 != new_game(3, World(cal())).hours_left


WEEK = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


@pytest.mark.parametrize(("log", "calendar", "code"), [
    ([Wait(0)], cal(), "bad_hours"),
    ([EndSlot(), Wait(5)], cal(), "not_enough_hours"),
    ([WaitFor("nobody")], cal(), "unknown_target"),
    ([WaitFor("always")], cal(events=[event("always", {"weekdays": WEEK})]), "no_such_day"),
])
def test_replay_refuses_a_log_holding_a_refused_command(log: list[Command], calendar: Calendar, code: str) -> None:
    with pytest.raises(Refused) as caught:
        replay(3, log, World(calendar))
    assert caught.value.reason == code


@pytest.mark.parametrize("target", ["sat", "", "nobody", "a b", "ünï", "x" * 500, "end_slot"])
def test_wait_for_round_trips_even_when_apply_would_refuse_it(target: str) -> None:
    command = WaitFor(target)
    assert from_wire(*to_wire(command)) == command
    kind, payload = to_wire(command)
    assert from_wire(kind, json.loads(json.dumps(payload))) == command


def test_wait_for_has_its_documented_stored_form() -> None:
    assert to_wire(WaitFor("midwinter")) == ("wait_for", {"target": "midwinter"})


@pytest.mark.parametrize("command", [Wait(0), Wait(-3), Wait(7), EndSlot(), WaitFor("nobody")])
def test_every_command_round_trips_including_ones_apply_would_refuse(command: Wait | EndSlot | WaitFor) -> None:
    assert from_wire(*to_wire(command)) == command


@pytest.mark.parametrize("payload", [
    {}, {"target": 1}, {"target": None}, {"target": True}, {"target": ["a"]}, {"target": "a", "extra": 1},
    {"targets": "a"}, {"hours": 1}, {"target": 1.5},
])
def test_wait_for_with_a_malformed_payload_is_bad_payload(payload: dict[str, Any]) -> None:
    with pytest.raises(Refused) as caught:
        from_wire("wait_for", payload)
    assert caught.value.reason == "bad_payload"


@pytest.mark.parametrize("kind", ["waitfor", "WaitFor", "wait-for", "wait_for ", "WAIT_FOR"])
def test_a_misspelled_wait_for_kind_is_unknown_command(kind: str) -> None:
    with pytest.raises(Refused) as caught:
        from_wire(kind, {"target": "sat"})
    assert caught.value.reason == "unknown_command"


def test_a_wait_for_payload_is_not_changed_by_reading_it() -> None:
    payload: dict[str, Any] = {"target": "sat"}
    from_wire("wait_for", payload)
    assert payload == {"target": "sat"}
