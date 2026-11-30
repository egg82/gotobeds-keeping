"""Wire form of Next, Serve and Trade: a kind string and a JSON-shaped payload."""
import json
from typing import Any

import pytest

from gotobeds_app.engine import Command, Next, Refused, Serve, Trade, from_wire, to_wire

COMMANDS: list[Command] = [Next(), Serve("d_three", "c1", "r1"), Serve("nobody", "zz", ""), Serve("", "", ""), Trade("t_one"),
            Trade("nobody"), Trade(""), Serve("a b", "é", "日本")]


def refusal(kind: str, payload: Any) -> str:
    with pytest.raises(Refused) as caught:
        from_wire(kind, payload)
    return caught.value.reason


@pytest.mark.parametrize("command", COMMANDS)
def test_round_trip(command: Command) -> None:
    assert from_wire(*to_wire(command)) == command


@pytest.mark.parametrize("command", COMMANDS)
def test_round_trip_survives_json(command: Command) -> None:
    kind, payload = to_wire(command)
    assert from_wire(kind, json.loads(json.dumps(payload))) == command


def test_documented_stored_forms() -> None:
    assert to_wire(Next()) == ("next", {})
    assert to_wire(Serve("v", "c", "r")) == ("serve", {"visit": "v", "condition": "c", "remedy": "r"})
    assert to_wire(Trade("v")) == ("trade", {"visit": "v"})


def test_the_commands_are_told_apart() -> None:
    assert from_wire("trade", {"visit": "v"}) == Trade("v")
    assert from_wire("serve", {"visit": "v", "condition": "c", "remedy": "r"}) == Serve("v", "c", "r")
    assert from_wire("next", {}) == Next()


@pytest.mark.parametrize("kind", ["NEXT", "Next", "nxt", " next", "serve ", "Trade", "trade_"])
def test_a_near_miss_kind_is_unknown_command(kind: str) -> None:
    assert refusal(kind, {}) == "unknown_command"


@pytest.mark.parametrize("payload", [{"x": 1}, {"visit": "v"}, {"hours": 1}, {"x": None}])
def test_next_with_any_field_is_bad_payload(payload: dict[str, Any]) -> None:
    assert refusal("next", payload) == "bad_payload"


GOOD: dict[str, object] = {"visit": "v", "condition": "c", "remedy": "r"}
BAD_VALUES = [1, 1.5, None, True, False, ["v"], {"a": "b"}]


@pytest.mark.parametrize("missing", GOOD)
def test_serve_with_a_missing_field_is_bad_payload(missing: str) -> None:
    assert refusal("serve", {k: v for k, v in GOOD.items() if k != missing}) == "bad_payload"


def test_serve_with_no_fields_or_an_extra_field_is_bad_payload() -> None:
    assert refusal("serve", {}) == "bad_payload"
    assert refusal("serve", {**GOOD, "extra": "x"}) == "bad_payload"
    assert refusal("serve", {"visit": "v", "condition": "c", "remedies": "r"}) == "bad_payload"


@pytest.mark.parametrize("field", GOOD)
@pytest.mark.parametrize("value", BAD_VALUES)
def test_serve_with_a_mistyped_field_is_bad_payload(field: str, value: Any) -> None:
    assert refusal("serve", {**GOOD, field: value}) == "bad_payload"


@pytest.mark.parametrize("payload", [{}, {"visit": "v", "extra": "x"}, {"visits": "v"}, {"condition": "c"}])
def test_trade_with_missing_or_extra_fields_is_bad_payload(payload: dict[str, Any]) -> None:
    assert refusal("trade", payload) == "bad_payload"


@pytest.mark.parametrize("value", BAD_VALUES)
def test_trade_with_a_mistyped_visit_is_bad_payload(value: Any) -> None:
    assert refusal("trade", {"visit": value}) == "bad_payload"


def test_an_unknown_id_is_a_good_payload_apply_refuses_later() -> None:
    assert from_wire("serve", {"visit": "nobody", "condition": "nothing", "remedy": "nope"}) == Serve("nobody", "nothing",
                                                                                                      "nope")
    assert from_wire("trade", {"visit": "nobody"}) == Trade("nobody")


def test_reading_a_payload_does_not_change_it() -> None:
    payload: dict[str, object] = dict(GOOD)
    from_wire("serve", payload)
    assert payload == GOOD
