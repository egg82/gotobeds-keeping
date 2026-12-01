"""The two authored fields for the player: a reply's `off_book` and a span's `you`."""
import pytest

from tests.content_contract.build import GONE, content, data, put
from tests.content_contract.test_format import refused

REPLY = ("visits", 0, "on_outcome", "o_tea")
SPAN = ("lines", 0, "spans", 0)


def test_off_book_and_you_load_and_default_to_off() -> None:
    d = put(put(data(), (*REPLY, "off_book"), True), (*SPAN, "you"), "address")
    c = content(d)
    assert c.visits[0].on_outcome["o_tea"].off_book is True
    assert c.visits[0].on_outcome["o_tonic"].off_book is False
    assert (c.lines[0].spans[0].you, c.lines[0].spans[1].you) == ("address", None)


@pytest.mark.parametrize("kind", ["address", "subject", "object", "possessive"])
def test_every_kind_of_you_is_accepted(kind: str) -> None:
    assert content(put(data(), (*SPAN, "you"), kind)).lines[0].spans[0].you == kind


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    ((*REPLY, "off_book"), "yes", "visits[0].on_outcome.o_tea.off_book", "bad_type"),
    ((*REPLY, "off_book"), 1, "visits[0].on_outcome.o_tea.off_book", "bad_type"),
    ((*SPAN, "you"), "name", "lines[0].spans[0].you", "bad_value"),
    ((*SPAN, "you"), 3, "lines[0].spans[0].you", "bad_type"),
])
def test_a_bad_field_is_refused_at_its_path(path: tuple[str | int, ...], value: object, where: str, reason: str) -> None:
    error = refused(put(data(), path, value))
    assert (error.where, error.reason) == (where, reason)


def test_the_fallback_text_is_required_beside_you() -> None:
    error = refused(put(put(data(), (*SPAN, "you"), "address"), (*SPAN, "text"), GONE))
    assert (error.where, error.reason) == ("lines[0].spans[0].text", "missing_field")
