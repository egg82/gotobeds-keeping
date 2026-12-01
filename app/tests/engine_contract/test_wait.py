"""The player's wait: WaitFor passes days until a feast or event begins, and its preview is exactly what happens."""
import json
import random
from collections.abc import Callable

import pytest

from gotobeds_app.engine import (
    Calendar,
    EndSlot,
    Refused,
    Slot,
    State,
    Wait,
    WaitFor,
    World,
    apply,
    from_wire,
    new_game,
    preview_wait,
    replay,
    to_wire,
)
from tests.engine_contract.calfix import DAY_OF, calendar

CAL = calendar()
SHORT = ["carter", "cobb", "quiet"]
TARGETS = ["carter", "cobb", "quiet", "nine_nights", "fair", "candlemas", "lady_day", "plough_monday"]


def reason(state: State, command: WaitFor, cal: Calendar = CAL) -> str:
    with pytest.raises(Refused) as caught:
        apply(state, command, World(cal))
    return caught.value.reason


def states(n: int) -> list[State]:
    """Many states: random play from several seeds, taking every state seen."""
    return [state for seed in range(n) for state in states_of(seed)]


def states_of(seed: int) -> list[State]:
    """The states one seed's random play passes through, about a third of them."""
    out: list[State] = []
    rng = random.Random(seed)
    state = new_game(seed, World(CAL))
    for _ in range(rng.randint(0, 150)):
        roll = rng.random()
        command = EndSlot() if roll < 0.7 else Wait(1) if roll < 0.9 else WaitFor(rng.choice(TARGETS))
        try:
            state = apply(state, command, World(CAL))
        except Refused:
            continue
        if rng.random() < 0.3:
            out.append(state)
    return out


def test_wait_for_the_carter_from_a_monday_passes_one_day() -> None:
    after = apply(new_game(1, World(CAL)), WaitFor("carter"), World(CAL))
    assert (after.day, after.slot, after.hours_left, after.turn) == (2, Slot.MORNING, 4, 1)


def test_wait_from_the_carter_day_itself_goes_on_to_the_next_one() -> None:
    tuesday = apply(new_game(1, World(CAL)), WaitFor("carter"), World(CAL))
    friday = apply(tuesday, WaitFor("carter"), World(CAL))
    assert friday.day == 5
    assert apply(friday, WaitFor("carter"), World(CAL)).day == 9   # next Tuesday


def test_wait_gives_up_the_rest_of_the_day_from_any_slot_and_hours() -> None:
    state = apply(apply(new_game(1, World(CAL)), EndSlot(), World(CAL)), Wait(3), World(CAL))
    assert (state.slot, state.hours_left) == (Slot.AFTERNOON, 1)
    after = apply(state, WaitFor("carter"), World(CAL))
    assert (after.day, after.slot, after.hours_left) == (2, Slot.MORNING, 4)


def test_a_run_begins_once_so_waiting_for_the_nine_nights_lands_on_the_first() -> None:
    first = apply(new_game(1, World(CAL)), WaitFor("nine_nights"), World(CAL))
    assert first.day == DAY_OF["mar16"]
    inside = apply(first, EndSlot(), World(CAL))
    assert apply(inside, WaitFor("nine_nights"), World(CAL)).day == DAY_OF["mar16"] + 365   # the next year's first night


def test_a_feast_is_a_target_and_a_dated_one_is_found() -> None:
    assert apply(new_game(1, World(CAL)), WaitFor("lady_day"), World(CAL)).day == DAY_OF["mar25"]
    plough = apply(new_game(1, World(CAL)), WaitFor("plough_monday"), World(CAL))
    assert (feast := CAL.facts(plough.day).feast) is not None and feast.id == "plough_monday"


def test_wait_works_from_a_closed_slot() -> None:
    night = new_game(1, World(CAL))
    while (night.day, night.slot) != (DAY_OF["mar16"], Slot.NIGHT):
        night = apply(night, EndSlot(), World(CAL))
    assert night.hours_left == 0 and apply(night, WaitFor("fair"), World(CAL)).day == DAY_OF["may1"]


def test_the_landing_morning_can_itself_be_closed() -> None:
    cal = calendar(events=[{"id": "shut", "name": "Shut", "closes": ["morning"], "when": {"weekdays": ["friday"]}}])
    after = apply(new_game(1, World(cal)), WaitFor("shut"), World(cal))
    assert (after.day, after.slot, after.hours_left) == (5, Slot.MORNING, 0)


def test_refusals_in_order() -> None:
    assert reason(new_game(1, World(CAL)), WaitFor("nobody")) == "unknown_target"
    assert reason(new_game(1, World(CAL)), WaitFor("")) == "unknown_target"
    gone = calendar(feasts=[{"id": "once", "name": "Once", "when": {"dates": ["2026-02-02"]}}])
    assert reason(new_game(1, World(gone)), WaitFor("once"), gone) == "no_such_day"   # only today, and none after
    far = calendar(feasts=[{"id": "later", "name": "Later", "when": {"dates": ["2030-01-01"]}}])
    assert reason(new_game(1, World(far)), WaitFor("later"), far) == "no_such_day"   # beyond the 400 days looked ahead


def test_a_refused_wait_changes_nothing() -> None:
    state = new_game(3, World(CAL))
    assert reason(state, WaitFor("nobody")) == "unknown_target"
    assert state == new_game(3, World(CAL))


def test_the_preview_lists_the_days_with_their_events() -> None:
    preview = preview_wait(new_game(1, World(CAL)), World(CAL), "lady_day")
    assert [d.day for d in preview.days] == list(range(1, DAY_OF["mar25"]))
    assert preview.arrives.day == DAY_OF["mar25"] and preview.arrives.feast is not None
    assert preview.days[0].feast is not None and preview.days[0].feast.id == "candlemas"   # today's feast passes too
    assert "nine_nights" in {e.id for d in preview.days for e in d.events}
    assert preview.due == () and preview.target == "lady_day"


def test_the_preview_changes_nothing() -> None:
    state = new_game(1, World(CAL))
    preview_wait(state, World(CAL), "fair")
    assert state == new_game(1, World(CAL))


@pytest.mark.parametrize("seed", range(12))
def test_the_commit_matches_the_preview_over_many_states(seed: int) -> None:
    seen = 0
    for i, state in enumerate(states_of(seed)):
        for target in TARGETS if i % 6 == 0 else SHORT:   # a long wait builds hundreds of days: fewer of those
            if reason_of(lambda: preview_wait(state, World(CAL), target)) is not None:
                continue   # a dated feast already behind us: refused alike by both (the next test)
            preview = preview_wait(state, World(CAL), target)
            after = apply(state, WaitFor(target), World(CAL))
            first, last = state.day, after.day
            assert [d.day for d in preview.days] == list(range(first, last)) and preview.days
            assert preview.arrives.day == last and preview.arrives == CAL.facts(last)
            assert [d for d in preview.days] == [CAL.facts(d) for d in range(first, last)]
            assert (after.slot, after.turn, after.seed, after.draws) == (Slot.MORNING, state.turn + 1, state.seed, state.draws)
            assert after.hours_left == (0 if CAL.is_closed(last, Slot.MORNING) else 4)
            assert CAL.facts(last).feast is not None or any(e.id == target for e in CAL.facts(last).events)
            if last - first <= 14:   # a short wait: no earlier day had the target begin
                holds = [any(m.id == target for m in (*CAL.facts(d).events, *filter(None, [CAL.facts(d).feast]))) for d in range(first - 1, last + 1)]
                begins = [holds[k] and not holds[k - 1] for k in range(1, len(holds))]   # days first .. last
                assert begins[-1] and not any(begins[1:-1])
            seen += 1
    assert seen > 0


def reason_of(call: Callable[[], object]) -> str | None:
    try:
        call()
    except Refused as r:
        return r.reason
    return None


def test_the_preview_refuses_exactly_when_apply_does() -> None:
    refused: set[str | None] = set()
    for i, state in enumerate(states(5)):
        for target in [*(TARGETS if i % 3 == 0 else SHORT), "nobody", ""]:
            applied = reason_of(lambda: apply(state, WaitFor(target), World(CAL)))
            assert applied == reason_of(lambda: preview_wait(state, World(CAL), target))
            refused.add(applied)
    assert refused == {None, "unknown_target", "no_such_day"}


def test_a_wait_replays_exactly() -> None:
    log = [Wait(2), WaitFor("carter"), EndSlot(), WaitFor("cobb"), WaitFor("lady_day"), EndSlot(), Wait(1)]
    state = new_game(5, World(CAL))
    for command in log:
        state = apply(state, command, World(CAL))
    assert replay(5, log, World(CAL)) == state
    assert replay(5, [from_wire(*to_wire(c)) for c in log], World(CAL)) == state


def test_the_wire_form() -> None:
    assert to_wire(WaitFor("carter")) == ("wait_for", {"target": "carter"})
    for command in (WaitFor("carter"), WaitFor(""), WaitFor("ünï")):
        kind, payload = to_wire(command)
        assert from_wire(kind, json.loads(json.dumps(payload))) == command


@pytest.mark.parametrize("payload", [{}, {"target": 3}, {"target": None}, {"target": True}, {"target": "a", "x": 1}, {"hours": 1}])
def test_a_bad_wait_for_payload_is_refused(payload: dict[str, object]) -> None:
    with pytest.raises(Refused) as caught:
        from_wire("wait_for", payload)
    assert caught.value.reason == "bad_payload"
