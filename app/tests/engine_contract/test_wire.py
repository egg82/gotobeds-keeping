"""Wire form: a kind string and a JSON-shaped payload, so a save's log holds no engine types."""
import json
from typing import Any

import pytest

from gotobeds_app.engine import Choose, EndSlot, Refused, Wait, from_wire, to_wire


def refusal(kind: str, payload: Any) -> str:
    with pytest.raises(Refused) as caught:
        from_wire(kind, payload)
    return caught.value.reason


@pytest.mark.parametrize("command", [EndSlot(), *(Wait(h) for h in (1, 2, 3, 4, 5, 12, 10**6))])
def test_round_trip(command: Wait | EndSlot) -> None:
    assert from_wire(*to_wire(command)) == command


@pytest.mark.parametrize("command", [EndSlot(), Wait(3)])
def test_round_trip_survives_json(command: Wait | EndSlot) -> None:
    kind, payload = to_wire(command)
    assert from_wire(kind, json.loads(json.dumps(payload))) == command


def test_documented_stored_forms() -> None:
    assert to_wire(Wait(3)) == ("wait", {"hours": 3})
    assert to_wire(EndSlot()) == ("end_slot", {})


@pytest.mark.parametrize("kind", ["", "teleport", "Wait", "WAIT", "end-slot", " wait", "wait ", "endslot"])
def test_unknown_kind_is_unknown_command(kind: str) -> None:
    assert refusal(kind, {}) == "unknown_command"
    assert refusal(kind, {"hours": 1}) == "unknown_command"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"hours": 1, "extra": 2},
        {"hour": 1},
        {"hours": "2"},
        {"hours": 2.0},
        {"hours": 2.5},
        {"hours": None},
        {"hours": True},
        {"hours": False},
        {"hours": [2]},
        {"hours": {"n": 2}},
    ],
)
def test_wait_with_a_malformed_payload_is_bad_payload(payload: dict[str, Any]) -> None:
    assert refusal("wait", payload) == "bad_payload"


@pytest.mark.parametrize("payload", [{"hours": 1}, {"x": None}, {"hours": True}])
def test_end_slot_with_any_field_is_bad_payload(payload: dict[str, Any]) -> None:
    assert refusal("end_slot", payload) == "bad_payload"


def test_a_good_wire_payload_is_not_changed_by_reading_it() -> None:
    payload: dict[str, Any] = {"hours": 2}
    from_wire("wait", payload)
    assert payload == {"hours": 2}


def test_choose_round_trips_in_its_stored_form() -> None:
    assert to_wire(Choose("v", "p")) == ("choose", {"visit": "v", "pick": "p"})
    assert from_wire("choose", {"visit": "v", "pick": "p"}) == Choose("v", "p")


@pytest.mark.parametrize("payload", [{}, {"visit": "v"}, {"visit": "v", "pick": 1}, {"visit": "v", "pick": "p", "x": 1}])
def test_choose_with_a_malformed_payload_is_bad_payload(payload: dict[str, Any]) -> None:
    assert refusal("choose", payload) == "bad_payload"
