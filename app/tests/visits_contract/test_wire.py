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
def test_round_trip_survives_json(command: Command) -> None:
    kind, payload = to_wire(command)
    assert from_wire(kind, json.loads(json.dumps(payload))) == command


def test_documented_stored_forms() -> None:
    assert to_wire(Next()) == ("next", {})
    assert to_wire(Serve("v", "c", "r")) == ("serve", {"visit": "v", "condition": "c", "remedy": "r"})
    assert to_wire(Trade("v")) == ("trade", {"visit": "v"})


GOOD: dict[str, object] = {"visit": "v", "condition": "c", "remedy": "r"}
BAD_VALUES = [1, None]


def test_serve_with_no_fields_or_an_extra_field_is_bad_payload() -> None:
    assert refusal("serve", {}) == "bad_payload"
    assert refusal("serve", {**GOOD, "extra": "x"}) == "bad_payload"
    assert refusal("serve", {"visit": "v", "condition": "c", "remedies": "r"}) == "bad_payload"


@pytest.mark.parametrize("field", GOOD)
@pytest.mark.parametrize("value", BAD_VALUES)
def test_serve_with_a_mistyped_field_is_bad_payload(field: str, value: Any) -> None:
    assert refusal("serve", {**GOOD, field: value}) == "bad_payload"


@pytest.mark.parametrize("value", BAD_VALUES)
def test_trade_with_a_mistyped_visit_is_bad_payload(value: Any) -> None:
    assert refusal("trade", {"visit": value}) == "bad_payload"
