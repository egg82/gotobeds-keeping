"""Wire forms of the new commands, and what stock is on day one."""
import pytest

from gotobeds_app.engine import HandOver, Make, Refused, from_wire, to_wire

from tests.make_contract import build as mb
from tests.visits_contract import build as vb


def test_make_wire_form() -> None:
    assert to_wire(Make("r_tonic")) == ("make", {"recipe": "r_tonic"})
    assert from_wire("make", {"recipe": "r_tonic"}) == Make("r_tonic")


def test_hand_over_wire_form() -> None:
    assert to_wire(HandOver("d_owe")) == ("hand_over", {"visit": "d_owe"})
    assert from_wire("hand_over", {"visit": "d_owe"}) == HandOver("d_owe")


@pytest.mark.parametrize("command", [Make(""), Make("nobody"), HandOver("nobody"), HandOver("")])
def test_round_trip_including_commands_apply_would_refuse(command: Make | HandOver) -> None:
    assert from_wire(*to_wire(command)) == command


@pytest.mark.parametrize("kind,payload", [
    ("make", {}), ("make", {"recipe": "r", "extra": 1}), ("make", {"recipe": 3}), ("make", {"recipe": None}),
    ("make", {"recipe": True}), ("make", {"visit": "r"}),
    ("hand_over", {}), ("hand_over", {"visit": "v", "extra": "x"}), ("hand_over", {"visit": 1}),
    ("hand_over", {"visit": None}), ("hand_over", {"recipe": "v"}),
])
def test_bad_payloads(kind: str, payload: dict[str, object]) -> None:
    with pytest.raises(Refused) as raised:
        from_wire(kind, payload)
    assert raised.value.reason == "bad_payload"


def test_day_one_stock_is_every_on_hand_sorted_with_zeros_dropped() -> None:
    state = vb.start(mb.world())
    assert state.stock == (("dew", 5), ("draught", 2), ("fern", 2), ("salt", 3), ("tea", 1))
    assert state.held("dew") == 5 and state.held("tea") == 1
    assert state.held("moss") == 0 and state.held("tonic") == 0 and state.held("nobody") == 0


def test_stock_follows_on_hand_overrides() -> None:
    state = vb.start(mb.world({"salt": 0, "moss": 4, "tonic": 7}))
    assert state.stock == (("dew", 5), ("draught", 2), ("fern", 2), ("moss", 4), ("tea", 1), ("tonic", 7))


def test_ingredient_and_remedy_ids_share_a_namespace() -> None:
    from gotobeds_app.engine import ContentFormatError, content_from_data

    data = mb.content_data()
    data["remedies"][0]["id"] = "salt"
    with pytest.raises(ContentFormatError) as raised:
        content_from_data(data)
    assert raised.value.reason == "duplicate_id"
